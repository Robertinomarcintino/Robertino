# -*- coding: utf-8 -*-
"""Stage-2 conventions (programme v1.5 s3b): D-034 unit loading as stage 1 (reused by import) with the D-035 spread
test, costs, cell list, parts, and the statistics shared by M1 / M2 / M4.

DISCOVERY DATA ONLY: bars come through ``research.p3_search.harness.load_unit`` which calls
``dataloader.load_bars(..., period="discovery")``. Nothing is generated, filled or altered.

D-035 spread test: an hour passes when its median spread is at most max(2 x the instrument's all-hours median,
that median + 2 points). Implemented by passing the limit to the stage-1 function ``effective_spread_points`` with
factor 1.0 (stage-1 code and defaults untouched).
Costs: effective spread (H1: the bar's own hour; H4/D1: the first passing hour at or after the bar's open) plus the
published round-trip commission (NaN = spread only). No financing is charged.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search import mining as M  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

D035_FLOOR_POINTS = 2.0
S1_CELLS_CSV = MT5 / "research" / "p3_search" / "tables" / "s1_cells.csv"


# ------------------------------------------------------------------------------------------
# D-035 spread test
# ------------------------------------------------------------------------------------------
def d035_limit(overall: float) -> float:
    """An hour passes when its median spread (points) <= this limit."""
    return max(2.0 * overall, overall + D035_FLOOR_POINTS)


def effective_spread_d035(hourly, overall: float, times, tf: str):
    """(spread in points per bar, entry_ok per bar) under D-035; same shape and meaning as the stage-1 function."""
    return H.effective_spread_points(hourly, d035_limit(overall), times, tf, factor=1.0)


# ------------------------------------------------------------------------------------------
# units and cells
# ------------------------------------------------------------------------------------------
@dataclass
class Unit:
    symbol: str
    tf: str
    t: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    A: np.ndarray
    sp: np.ndarray          # effective spread, price units, per bar
    ok: np.ndarray          # D-035: bar's hour passes the spread test (H1 entry rule)
    comm: float             # round-trip commission, price units
    known_comm: bool
    n_fail: int
    frame: pd.DataFrame = None


def prep_unit(row: dict, tf: str, st, period: str = "discovery", lock: dict = None) -> Unit:
    """Load one instrument (D-034 history start), attach the D-035 spread and the commission. ``period`` / ``lock``: only research/p3_exact passes them (period "exact"); the defaults are the earlier call."""
    sym = row["symbol"]
    u = H.load_unit(row["file_name"], tf, **H._period_kw(period, lock))
    assert u.attrs.get("broken_bar_rule") == "D-046", "D-046 not applied to %s %s" % (sym, tf)
    if len(u) < 50:
        raise ValueError("fewer than 50 bars")
    if sym not in st.tables or not np.isfinite(st.overall.get(sym, np.nan)):
        raise KeyError("no spread statistics for %s" % sym)
    t = u["time"].to_numpy(np.int64)
    hourly, ov = H.hourly_table(st, sym)
    pts, ok = effective_spread_d035(hourly, ov, t, tf)
    comm, known = C.commission_price_table(sym)
    return Unit(sym, tf, t, *(u[k].to_numpy(np.float64) for k in ("open", "high", "low", "close")),
                atr_wilder(u), pts * st.points[sym], ok, float(comm[sym]), bool(known), int((~ok).sum()), u)


def parse_cells(text) -> set | None:
    """"tf|track|group,tf|track|group" -> {(tf, track, group)}; empty text -> None (no filter)."""
    if not text:
        return None
    out = set()
    for part in str(text).split(","):
        part = part.strip()
        if part:
            bits = tuple(x.strip() for x in part.split("|"))
            if len(bits) != 3:
                raise ValueError("cell %r is not tf|track|group" % part)
            out.add(bits)
    return out or None


def select_cells(cells: list, only: set | None) -> list:
    """Pure selection: the cells (dicts with tf, track, group) named in ``only``, in their original order and
    unchanged; ``only`` None or empty returns the list as it is."""
    if not only:
        return cells
    return [c for c in cells if (c["tf"], c["track"], c["group"]) in only]


def cell_rows(tf: str, only: set | None = None) -> list:
    """[{tf, track, group, rows}] of the stage-1 active groups, "-24" copies of a share in the same cell removed
    (D-034). Further exclusions (no qualifying year, no spread statistics) happen in ``prep_cell``."""
    g = C.universe_table()
    out = []
    for tr, grp, d in C.active_groups(g, tf):
        if only is not None and (tf, tr, grp) not in only:
            continue
        rows = d.to_dict("records")
        syms = {r["symbol"] for r in rows}
        keep, drop = [], []
        for r in rows:
            if r["symbol"].endswith("-24") and r["symbol"][:-3] in syms:
                drop.append({"tf": tf, "track": tr, "group": grp, "symbol": r["symbol"],
                             "error": "excluded (D-034): 24-hour copy of %s in the same cell" % r["symbol"][:-3]})
            else:
                keep.append(r)
        out.append({"tf": tf, "track": tr, "group": grp, "rows": keep, "dropped": drop})
    return out


def prep_cell(cell: dict, limit: int = 0):
    """(units, errors, boundary, how, share_fixed) for one cell; units empty and boundary None if the cell is dropped
    (fewer than 5 instruments left, D-034)."""
    st, _ = C.cost_tables()
    tf = cell["tf"]
    units, errors = [], list(cell.get("dropped", []))
    rows = cell["rows"][:limit] if limit else cell["rows"]
    for r in rows:
        try:
            units.append(prep_unit(r, tf, st))
        except H.NoHistory as e:
            errors.append({"tf": tf, "track": cell["track"], "group": cell["group"], "symbol": r["symbol"],
                           "error": "NoHistory (D-034): %s" % e})
        except Exception as e:      # noqa: BLE001 - recorded, instrument skipped (rule 7)
            errors.append({"tf": tf, "track": cell["track"], "group": cell["group"], "symbol": r["symbol"],
                           "error": "%s: %s" % (type(e).__name__, e)})
    if len(units) < (C.MIN_GROUP if not limit else 1):
        errors.append({"tf": tf, "track": cell["track"], "group": cell["group"], "symbol": "(cell)",
                       "error": "cell dropped (D-034): %d instruments left, minimum %d" % (len(units), C.MIN_GROUP)})
        return [], errors, None, None, None
    bnd, share, how = H.cell_boundary(cell["track"], [u.t for u in units])
    return units, errors, bnd, how, share


def stage1_cell_set() -> set:
    """{(tf, track, group)} of the 28 cells of stage 1 (P3-0020)."""
    d = pd.read_csv(S1_CELLS_CSV, comment="#")
    return set(zip(d["tf"], d["track"], d["group"]))


def range_text(units_list) -> str:
    from research.common import dataloader as dl
    t0 = min(int(u.t[0]) for u in units_list)
    t1 = max(int(u.t[-1]) for u in units_list)
    return "%s .. %s (discovery)" % (dl.epoch_text(t0, True), dl.epoch_text(t1, True))


# ------------------------------------------------------------------------------------------
# statistics
# ------------------------------------------------------------------------------------------
def profit_factor(r) -> float:
    r = np.asarray(r, float)
    gp, gl = r[r > 0].sum(), -r[r < 0].sum()
    if gl == 0:
        return float("inf") if gp > 0 else float("nan")
    return float(gp / gl)


def trade_stats(r, key, inst) -> dict:
    """n, mean R, win rate, PF, t of the sums of R per ``key`` (week / month; one-sample t over the keys that have
    trades, as stage 1), number of keys, share of instruments with a positive sum of R."""
    r = np.asarray(r, float)
    n = len(r)
    if n == 0:
        return {"n": 0, "mean_r": np.nan, "win_rate": np.nan, "pf": np.nan, "t_sums": np.nan, "n_keys": 0,
                "share_inst_pos": np.nan, "n_inst": 0}
    t, W, mean = M.weekly_t_events(np.asarray(key), r)
    s = pd.Series(r).groupby(np.asarray(inst)).sum()
    return {"n": int(n), "mean_r": float(mean), "win_rate": float((r > 0).mean()), "pf": profit_factor(r),
            "t_sums": float(t), "n_keys": int(W), "share_inst_pos": float((s > 0).mean()), "n_inst": int(len(s))}


def pctile(sample, obs) -> float:
    """Percent of the random sets strictly below the observed value (ties half), as ``screen.BenchmarkResult``."""
    s = np.asarray(sample, float)
    s = s[np.isfinite(s)]
    if len(s) == 0 or not np.isfinite(obs):
        return float("nan")
    return float(100.0 * ((s < obs).sum() + 0.5 * (s == obs).sum()) / len(s))
