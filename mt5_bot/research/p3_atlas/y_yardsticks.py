# -*- coding: utf-8 -*-
"""Yardsticks Y1-Y4 against the random benchmark Y0, per (track, group, timeframe), discovery data.

Harness (programme s1): signal at the close of bar i, entry at the open of bar i+1 with the measured
spread, commission in points (NaN = spread only), stop 2 A, time exit 32 bars (Y3: 8), one position at a
time per instrument, R = result / (2 A). Pooled with screen.screen_group; Y0 = random_benchmark with the
same number of long and short trades, 1,000 resamples, seed logged.

Definitions (text hashed into the registry):
Y1 close > highest high of the previous 55 bars -> long; close < lowest low of the previous 55 bars -> short
   (state, evaluated on every bar; the one-at-a-time rule spaces the trades)
Y2 EMA20 crosses above EMA60 (EMA20 > EMA60 now and <= on the previous bar) -> long; crosses below -> short
Y3 close < SMA20 - 2.5 std20 (std ddof 1) -> long; close > SMA20 + 2.5 std20 -> short (traded back to the mean)
Y4 on bars whose index (from the first bar of the instrument's series) is a multiple of 60 and >= 250:
   long if close > close 250 bars earlier, short if lower
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from sim import screen  # noqa: E402
from sim.features import Ctx as FCtx, atr_wilder  # noqa: E402
from sim.outcomes import ExitRule, outcomes_for_bars  # noqa: E402

SEED = 20261203
N_RES = 1000
EXIT_TEXT = "entry next bar open; stop 2A (ATR20 Wilder at signal bar); time exit %d bars; one position at a time"
DEFS = {
    "Y1": ("close > highest high of previous 55 bars (long); close < lowest low of previous 55 bars (short)", 32),
    "Y2": ("EMA20 crosses above EMA60 (long); crosses below (short); EMA span n, adjust=False, min_periods n", 32),
    "Y3": ("close < SMA20 - 2.5 std20 (long); close > SMA20 + 2.5 std20 (short); std ddof=1", 8),
    "Y4": ("every 60th bar index (>=250): long if close > close[-250], short if lower", 32),
}


def definition_text(y: str) -> str:
    d, tb = DEFS[y]
    return "%s | %s | %s | cost model cm-mt5-0.1; commission NaN=0" % (y, d, EXIT_TEXT % tb)


def masks(u: pd.DataFrame, step: int) -> dict:
    """{Y: (mask_long, mask_short)} from bars <= i only."""
    cx = FCtx(u, step=step)
    c, h, l = cx.c, cx.h, cx.l
    n = len(c)
    out = {}
    hh = pd.Series(h).shift(1).rolling(55).max().to_numpy()
    ll = pd.Series(l).shift(1).rolling(55).min().to_numpy()
    with np.errstate(invalid="ignore"):
        out["Y1"] = (c > hh, c < ll)
        e20, e60 = cx.ema(20), cx.ema(60)
        up = e20 > e60
        dn = e20 < e60
        pu = np.concatenate(([False], up[:-1]))
        pdn = np.concatenate(([False], dn[:-1]))
        valid_prev = np.concatenate(([False], np.isfinite(e60[:-1])))
        out["Y2"] = (up & ~pu & valid_prev, dn & ~pdn & valid_prev)
        sma, sd = cx.bb()
        z_ok = sd > 0
        out["Y3"] = (z_ok & (c < sma - 2.5 * sd), z_ok & (c > sma + 2.5 * sd))
        idx = np.arange(n)
        sched = (idx % 60 == 0) & (idx >= 250)
        r250 = c - np.concatenate((np.full(250, np.nan), c[:-250])) if n > 250 else np.full(n, np.nan)
        out["Y4"] = (sched & (r250 > 0), sched & (r250 < 0))
    return out


def unit_items(row, tf):
    sym = row["symbol"]
    u = C.load_unit(row["file_name"], tf)
    st, _ = C.cost_tables()
    comm, known = C.commission_price_table(sym)
    A = atr_wilder(u)
    ocs = {tb: outcomes_for_bars(u, ExitRule(2.0, tb, name="Y%d" % tb), symbol=sym, spread_table=st,
                                 commission_table=comm, atr=A) for tb in (32, 8)}
    return u, ocs, masks(u, C.STEP[tf]), known


def _row(y, tr, g, tf, leg, gr: screen.GroupResult, n_instr: int) -> dict:
    s = gr.summary
    bm = gr.bench_means
    fin = bm[np.isfinite(bm)] if bm is not None else np.array([])
    return {"yardstick": y, "tf": tf, "track": tr, "group": g, "leg": leg, "n_instruments": n_instr,
            "n_trades": s["n"], "win_rate": s["win_rate"], "profit_factor": s["profit_factor"],
            "reward_risk": s["reward_to_risk"], "mean_r": s["mean_r"], "t_stat": s["t_stat"],
            "n_first_half": s["first_half"]["n"], "mean_r_first_half": s["first_half"]["mean_r"],
            "n_second_half": s["second_half"]["n"], "mean_r_second_half": s["second_half"]["mean_r"],
            "share_instr_positive": s["share_symbols_positive"],
            "y0_mean_r": float(fin.mean()) if len(fin) else np.nan,
            "y0_p05": float(np.percentile(fin, 5)) if len(fin) else np.nan,
            "y0_p95": float(np.percentile(fin, 95)) if len(fin) else np.nan,
            "y0_n_resamples": int(len(fin)), "percentile_vs_y0": gr.bench_percentile, "seed": SEED}


def worker(task):
    """One (tf, track, group) with its instrument rows: all four yardsticks, three legs."""
    tf, tr, g, rows = task
    units = {}
    meta0, ts, spread_only = [], [], []
    for row in rows:
        try:
            u, ocs, mk, known = unit_items(row, tf)
        except FileNotFoundError as e:
            return {"error": "FileNotFoundError: %s" % e, "skipped": True}
        units[row["symbol"]] = (u, ocs, mk)
        meta0.append(C.unit_meta(row, tf, tr, g, u))
        if not known:
            spread_only.append(row["symbol"])
    out_rows, per_rows = [], []
    for y, (_d, tb) in DEFS.items():
        both, lng, sht = {}, {}, {}
        for sym, (u, ocs, mk) in units.items():
            ml, ms = mk[y]
            oc = ocs[tb]
            both[sym] = (oc, ml, ms)
            lng[sym] = (oc, ml, None)
            sht[sym] = (oc, None, ms)
        for leg, items in (("both", both), ("long", lng), ("short", sht)):
            gr = screen.screen_group(items, n_resamples=N_RES, seed=SEED)
            out_rows.append(_row(y, tr, g, tf, leg, gr, len(items)))
            if leg == "both" and len(gr.per_symbol):
                p = gr.per_symbol.reset_index()
                for r in p.to_dict("records"):
                    per_rows.append({"yardstick": y, "tf": tf, "track": tr, "group": g, **r})
    return {"meta": {"t_first": min(m["t_first"] for m in meta0 if m["n_bars"]),
                     "t_last": max(m["t_last"] for m in meta0 if m["n_bars"]), "n_bars": 1},
            "rows": out_rows, "per": per_rows, "spread_only": spread_only,
            "n_bars_total": sum(m["n_bars"] for m in meta0)}


def group_tasks(tfs=C.TFS):
    g = C.universe_table()
    tasks = []
    for tf in tfs:
        for tr, grp, d in C.active_groups(g, tf):
            if C.LIMIT:
                d = d.head(C.LIMIT)
            tasks.append((tf, tr, grp, d.to_dict("records")))
    # largest work first
    return sorted(tasks, key=lambda t: -len(t[3]) * {"H1": 12, "H4": 3, "D1": 1}[t[0]])


def run(ctx: C.Ctx, tasks=None):
    tasks = tasks or group_tasks()
    raw = C.pool_map(worker, tasks)
    res = []
    for r, t in zip(raw, tasks):
        if "error" in r:
            ctx.errors.append({"tf": t[0], "track": t[1], "group": t[2], "symbol": "(group)", "error": r["error"]})
        else:
            res.append(r)
    ctx.set_range(*C.range_of([{"meta": r["meta"]} for r in res]))
    df = pd.DataFrame([x for r in res for x in r["rows"]])
    df = df.sort_values(["tf", "track", "group", "yardstick", "leg"]).reset_index(drop=True)
    ctx.table(df, "y_yardsticks.csv")
    ctx.table(pd.DataFrame([x for r in res for x in r["per"]]), "y_per_instrument.csv")
    so = sorted({s for r in res for s in r["spread_only"]})
    ctx.table(pd.DataFrame({"symbol": so}), "y_spread_only_symbols.csv")
    C.write_errors(ctx)
    return ctx.finish({"seed": SEED, "n_resamples": N_RES, "definitions": {y: definition_text(y) for y in DEFS}})


def main():
    ctx = C.Ctx("Y", "research/p3_atlas/y_yardsticks.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
