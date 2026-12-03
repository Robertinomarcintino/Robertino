# -*- coding: utf-8 -*-
"""A9 part 4: spread as a share of risk. Cost in R of entering at a given hour of the week:
cost_R(hour of week, percentile p, timeframe) = spread_p [points] x point / (2 A_tf).

* spread_p: 25th, 50th, 75th, 90th, 99th percentile of the tick spread of that weekday and hour (tick table
  spread_by_hour_ticks.tsv: last 40 days of ticks, 10 for shares; last row per key wins). Hours without ticks stay empty.
* A_tf: median ATR(20) Wilder of the instrument's last 250 DISCOVERY bars on that timeframe (H1; H4 = resampling of
  real H1; D1), in price units. The spread is from recent ticks, A from the end of discovery (2018 long track, 2021
  recent track): the same limit as study A6.
* every instrument of track long/recent, not a duplicate contract, that has ticks (no affordability filter).
By group: median over the group's instruments of each instrument's cost_R at that hour and percentile."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_weekend import wk_common as W  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

PCOLS = ("p25", "median", "p75", "p90", "p99")
PNAMES = ("p25", "p50", "p75", "p90", "p99")
NAMED = ("EURUSD", "XAUUSD", "US500", "GER40")
TFS = ("H1", "H4", "D1")


def read_ticks(path=C.SPREAD_TSV) -> pd.DataFrame:
    df = pd.read_csv(path, sep="\t")
    return df.drop_duplicates(subset=["symbol", "weekday", "hour"], keep="last")


def a_last250(u: pd.DataFrame) -> float:
    A = atr_wilder(u)[-250:]
    A = A[np.isfinite(A)]
    return float(np.median(A)) if len(A) else np.nan


def worker(arg):
    row, tick = arg
    out = {"symbol": row["symbol"], "track": row["track"], "group": row["group"]}
    A = {}
    for tf in TFS:
        try:
            A[tf] = a_last250(W.load_unit(row["file_name"], tf))
        except (FileNotFoundError, W.ExcludedUnit):
            A[tf] = np.nan
    pt = float(tick["point"].iloc[-1])
    how = (tick["weekday"].to_numpy(int) * 24 + tick["hour"].to_numpy(int))
    mats = {}
    for tf in TFS:
        m = np.full((5, 168), np.nan)
        for pi, pc in enumerate(PCOLS):
            m[pi, how] = tick[pc].to_numpy(float) * pt / (2.0 * A[tf]) if A[tf] > 0 else np.nan
        mats[tf] = m
    out.update({"A": A, "point": pt, "mats": mats, "n_days_median": float(tick["n_days"].median()),
                "n_hours_with_ticks": int(len(tick))})
    return out


def run(ctx: W.WCtx, rows=None, nproc=2):
    rows = rows if rows is not None else W.universe_rows().to_dict("records")
    ticks = read_ticks()
    by = {s: g for s, g in ticks.groupby("symbol")}
    missing = [r["symbol"] for r in rows if r["symbol"] not in by]
    tasks = [(r, by[r["symbol"]]) for r in rows if r["symbol"] in by]
    raw = C.pool_map(worker, tasks, nproc)
    res = []
    for r, tk in zip(raw, tasks):
        if isinstance(r, dict) and "error" in r:
            ctx.errors.append({"tf": "H1", "track": tk[0]["track"], "group": tk[0]["group"], "symbol": tk[0]["symbol"], "error": r["error"]})
        else:
            res.append(r)
    ctx.set_range(915447600, 1640995199)       # placeholder replaced below
    # date range of the A window (last 250 bars) is not a single range; the footer states the tick source instead
    ctx.date_range = "A from last 250 discovery bars (to 2018-12-31 long / 2021-12-31 recent); spread from last 40 d of ticks (10 d shares)"
    gh, gs, named, inst = [], [], [], []
    groups = {}
    for r in res:
        groups.setdefault((r["track"], r["group"]), []).append(r)
    for (tr, grp), rs in sorted(groups.items()):
        for tf in TFS:
            ok = [x for x in rs if np.isfinite(x["A"][tf]) and x["A"][tf] > 0]
            if not ok:
                continue
            st = np.stack([x["mats"][tf] for x in ok])             # (instr, 5, 168)
            with np.errstate(all="ignore"):
                med = np.nanmedian(st, axis=0)                      # (5, 168)
            for how in range(168):
                gh.append({"track": tr, "group": grp, "tf": tf, "weekday": how // 24, "hour": how % 24, "how": how,
                           "n_instruments": int(np.isfinite(st[:, 1, how]).sum()),
                           **{"cost_R_" + PNAMES[i]: med[i, how] for i in range(5)}})
            row = {"track": tr, "group": grp, "tf": tf, "n_instruments": len(ok),
                   "median_A_over_median_spread_ratio": np.nan}
            for i in range(5):
                v = med[i][np.isfinite(med[i])]
                row["hourly_median_of_cost_R_" + PNAMES[i]] = float(np.median(v)) if len(v) else np.nan
                row["worst_hour_cost_R_" + PNAMES[i]] = float(v.max()) if len(v) else np.nan
            # share of the week's hours where the group's median cost exceeds 0.1 R / 0.25 R (p50 and p90)
            for i in (1, 3):
                v = med[i][np.isfinite(med[i])]
                for thr in (0.1, 0.25):
                    row["share_hours_%s_gt_%gR" % (PNAMES[i], thr)] = float((v > thr).mean()) if len(v) else np.nan
            gs.append(row)
    for r in res:
        for tf in TFS:
            m = r["mats"][tf]
            v = m[1][np.isfinite(m[1])]
            v90 = m[3][np.isfinite(m[3])]
            inst.append({"symbol": r["symbol"], "track": r["track"], "group": r["group"], "tf": tf, "A_price": r["A"][tf],
                         "point": r["point"], "hourly_median_cost_R_p50": float(np.median(v)) if len(v) else np.nan,
                         "hourly_median_cost_R_p90": float(np.median(v90)) if len(v90) else np.nan,
                         "n_days_median": r["n_days_median"]})
        if r["symbol"] in NAMED:
            for tf in TFS:
                for how in range(168):
                    named.append({"symbol": r["symbol"], "tf": tf, "weekday": how // 24, "hour": how % 24, "how": how,
                                  **{"cost_R_" + PNAMES[i]: r["mats"][tf][i, how] for i in range(5)}})
    ctx.table(pd.DataFrame(gs), "p4_group_summary.csv")
    ctx.table(pd.DataFrame(gh), "p4_group_by_hour.csv")
    nd = pd.DataFrame(named)
    ctx.table(nd, "p4_named_by_hour.csv")
    ctx.table(pd.DataFrame(inst), "p4_instrument_summary.csv")
    ctx.table(pd.DataFrame({"symbol": missing}), "p4_symbols_without_ticks.csv")
    C.write_errors(ctx)
    ctx.table(W.dropped_24_table(), "dropped_24_symbols.csv")
    figure(ctx, nd)
    return ctx.finish({"n_instruments": len(res), "n_without_ticks": len(missing)})


def figure(ctx, nd):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    e = nd[nd["symbol"] == "EURUSD"]
    if len(e) == 0:
        return
    fig, ax = plt.subplots(figsize=(12, 4.8))
    for tf, col in (("H1", "#4c78a8"), ("D1", "#f58518")):
        d = e[e["tf"] == tf].sort_values("how")
        ax.plot(d["how"], d["cost_R_p50"], color=col, lw=1.6, label="%s, median" % tf)
        ax.plot(d["how"], d["cost_R_p90"], color=col, lw=1.0, ls="--", label="%s, 90th percentile" % tf)
    ax.set_yscale("log")
    ax.set_xticks(range(0, 168, 24))
    ax.set_xticklabels(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    ax.set_xlabel("hour of the week (broker server time, 0 = Monday 00:00)")
    ax.set_ylabel("spread / (2 A), cost of an entry in R")
    ax.set_title("EURUSD: spread as a share of a 2 A stop, H1 against D1 (spread: recent ticks; A: last 250 discovery bars)")
    ax.legend(fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    ctx.figure(fig, "p4_eurusd_cost_in_R_by_hour.png")
    plt.close(fig)


def main():
    ctx = W.WCtx("P4W", "research/p3_weekend/a9_part4_spread.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
