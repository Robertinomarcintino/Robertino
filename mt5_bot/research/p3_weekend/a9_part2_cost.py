# -*- coding: utf-8 -*-
"""A9 part 2: what avoiding a break costs: one extra exit and one extra entry. H1 bars, every instrument of track
long/recent, not a duplicate contract (no affordability filter), D-031 history start.

For every break: spread of the last H1 hour before it (the bar's weekday/hour median from the tick table), spread of
the first H1 hour after it, one round trip of commission (published; NaN = 0). In A (A = ATR(20) at the last bar
before the break) and in R of a 2 A stop (= / 2A):
  cost_full     spread_before + spread_after + commission        (both sides crossed: the upper figure)
  cost_engine   (spread_before + spread_after) / 2 + commission  (what the simulator charges: a long pays the spread
                on the way in, a short on the way out; mean of the two directions)
  tickopen  spread_after replaced by the tick table's spread of the first hour of the week that has ticks (Monday
                00:00 server time for FX: the bars' first bar after the weekend is mostly 01:00, so the bars cannot show
                the first hour; meaningful for weekend breaks only).
  cost_after_good  spread_after replaced by the spread of the first hour at or after the reopen whose median spread
                is <= 2 x the instrument's all-hours median (D-031 convention), + spread_before + commission.
The tick table is the spread of the last 40 days of ticks (10 for shares) applied to the whole history, as in A6."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_weekend import wk_common as W  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

NAMED = ("EURUSD", "XAUUSD", "US500", "GER40")
COLS = ("sb_R", "sa_R", "comm_R", "full_R", "engine_R", "good_R", "tickopen_R", "full_A")


def worker(row):
    sym = row["symbol"]
    u = W.load_unit(row["file_name"], "H1")
    t = u["time"].to_numpy(np.int64)
    A = atr_wilder(u)
    j, cls, a = W.break_events(t, A)
    st, _ = C.cost_tables()
    hourly, ov = W.hourly_table(st, sym)
    pt = st.points[sym]
    comm, known = C.commission_price_table(sym)
    sb = st.spread_price(sym, t[j - 1])
    sa = st.spread_price(sym, t[j])
    good_pts, _ = W.effective_spread(hourly, ov, t[j], "H4")
    sg = good_pts * pt
    raw_tab = st.tables[sym].reshape(168)
    fin = np.nonzero(np.isfinite(raw_tab))[0]
    s_open = float(raw_tab[fin[0]] * pt) if len(fin) else np.nan       # first hour of the week with ticks
    cm = comm[sym]
    d = 2.0 * a
    out = {"sb_R": sb / d, "sa_R": sa / d, "comm_R": np.full(len(j), cm) / d, "full_R": (sb + sa + cm) / d,
           "engine_R": ((sb + sa) / 2 + cm) / d, "good_R": (sb + sg + cm) / d,
           "tickopen_R": (sb + s_open + cm) / d, "full_A": (sb + sa + cm) / a}
    return {"meta": {"symbol": sym, "track": row["track"], "group": row["group"], "t_first": int(t[0]), "t_last": int(t[-1]),
                     "commission_known": bool(known)},
            "cls": cls, "vals": {k: v.astype(np.float32) for k, v in out.items()}}


def summ(x) -> dict:
    x = np.asarray(x, np.float64)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return {}
    return {"median": np.median(x), "mean": x.mean(), "p90": np.percentile(x, 90), "p99": np.percentile(x, 99)}


def run(ctx: W.WCtx, rows=None, nproc=2):
    rows = rows if rows is not None else W.universe_rows().to_dict("records")
    raw = C.pool_map(worker, rows, nproc)
    res = []
    for r, row in zip(raw, rows):
        if isinstance(r, dict) and "error" in r:
            ctx.errors.append({"tf": "H1", "track": row["track"], "group": row["group"], "symbol": row["symbol"], "error": r["error"]})
        else:
            res.append(r)
    ctx.set_range(min(r["meta"]["t_first"] for r in res), max(r["meta"]["t_last"] for r in res))
    grp_rows, named_rows, inst_rows = [], [], []
    groups = {}
    for r in res:
        groups.setdefault((r["meta"]["track"], r["meta"]["group"]), []).append(r)
    for (tr, grp), rs in sorted(groups.items()):
        for cl in (0, 1, 2):
            pooled = {k: np.concatenate([x["vals"][k][x["cls"] == cl] for x in rs]) for k in COLS}
            n = len(pooled["full_R"])
            if n == 0:
                continue
            row = {"track": tr, "group": grp, "break_class": W.CLASS_NAMES[cl], "n_instruments": len(rs),
                   "n_instruments_spread_only": int(sum(not x["meta"]["commission_known"] for x in rs)), "n_breaks": n}
            for k in COLS:
                for nm, v in summ(pooled[k]).items():
                    row["%s_%s" % (k, nm)] = v
            grp_rows.append(row)
    for r in res:
        m = r["meta"]
        for cl in (0, 1, 2):
            mk = r["cls"] == cl
            if not mk.any():
                continue
            row = {"symbol": m["symbol"], "track": m["track"], "group": m["group"], "break_class": W.CLASS_NAMES[cl],
                   "commission_known": m["commission_known"], "n_breaks": int(mk.sum())}
            for k in COLS:
                for nm, v in summ(r["vals"][k][mk]).items():
                    row["%s_%s" % (k, nm)] = v
            inst_rows.append(row)
    inst = pd.DataFrame(inst_rows)
    ctx.table(pd.DataFrame(grp_rows), "p2_cost_by_group.csv")
    ctx.table(inst[inst["symbol"].isin(NAMED)], "p2_cost_named.csv")
    ctx.table(inst, "p2_cost_instrument.csv")
    C.write_errors(ctx)
    ctx.table(W.dropped_24_table(), "dropped_24_symbols.csv")
    return ctx.finish({"n_instruments": len(res)})


def main():
    ctx = W.WCtx("P2W", "research/p3_weekend/a9_part2_cost.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
