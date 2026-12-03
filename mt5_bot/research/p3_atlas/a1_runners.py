# -*- coding: utf-8 -*-
"""A1 Anatomy of runners (description only; runner labels look ahead and are never features).

Runner = zigzag leg of >= 6 A from a swing point with setbacks < 2 A (sim/runners.find_runners).
The zigzag does not depend on the size threshold, so one pass at 4 A gives the 4/6/8/10 A tail counts;
censored legs (still open at the end of the data) are excluded everywhere.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from sim.features import atr_wilder  # noqa: E402
from sim.runners import find_runners  # noqa: E402

MAIN = 6.0
THRESHOLDS = (4.0, 6.0, 8.0, 10.0)
SETBACK = 2.0


def worker(task):
    tf, tr, grp, row = task
    u = C.load_unit(row["file_name"], tf)
    A = atr_wilder(u)
    valid = np.isfinite(A) & (A > 0)
    rl = find_runners(u, A, min_move_atr=min(THRESHOLDS), max_setback_atr=SETBACK)
    tab = rl.table[~rl.table["censored"]].reset_index(drop=True)
    t = u["time"].to_numpy(np.int64)
    inside = np.zeros(len(u), bool)
    m6 = tab[tab["size_atr"] >= MAIN]
    for s, e in zip(m6["start_idx"].to_numpy(), m6["extreme_idx"].to_numpy()):
        inside[s:e + 1] = True
    year_all = pd.to_datetime(t, unit="s").year.to_numpy()
    bars_by_year = pd.Series(year_all[valid]).value_counts().to_dict()
    out = {"meta": C.unit_meta(row, tf, tr, grp, u), "n_valid": int(valid.sum()),
           "n_inside": int((inside & valid).sum()), "bars_by_year": bars_by_year}
    r = tab[["direction", "length_bars", "size_atr", "max_pullback_atr"]].copy()
    r["year"] = year_all[tab["start_idx"].to_numpy()] if len(tab) else np.zeros(0, int)
    wd, hr = C.weekday_of(t), (t // 3600) % 24
    r["hour"] = hr[tab["start_idx"].to_numpy()] if len(tab) else np.zeros(0, int)
    r["weekday"] = wd[tab["start_idx"].to_numpy()] if len(tab) else np.zeros(0, int)
    out["runners"] = r
    out["bars_hour"] = np.bincount(hr[valid], minlength=24)
    out["bars_weekday"] = np.bincount(wd[valid], minlength=7)
    return out


def _stats(r: pd.DataFrame, n_valid: int, n_inside: int) -> dict:
    m = r[r["size_atr"] >= MAIN]
    o = {"n_valid_bars": n_valid, "n_runners": len(m),
         "runners_per_1000_bars": 1000.0 * len(m) / n_valid if n_valid else np.nan,
         "share_bars_inside": n_inside / n_valid if n_valid else np.nan,
         "share_up": float((m["direction"] == 1).mean()) if len(m) else np.nan}
    for col, nm in (("length_bars", "len"), ("size_atr", "size"), ("max_pullback_atr", "pb")):
        for k, v in C.quartiles(m[col]).items():
            o["%s_%s" % (nm, k)] = v
    for T in THRESHOLDS:
        o["per1000_ge_%gA" % T] = 1000.0 * int((r["size_atr"] >= T).sum()) / n_valid if n_valid else np.nan
    return o


def run(ctx: C.Ctx, tasks=None):
    tasks = tasks or C.all_tasks()
    tasks = sorted(tasks, key=lambda x: {"H1": 0, "H4": 1, "D1": 2}[x[0]])
    res = C.collect(C.pool_map(worker, tasks), tasks, ctx)
    t0, t1 = C.range_of(res)
    ctx.set_range(t0, t1)
    inst_rows, grp_rows, year_rows, thr_rows, hour_rows, wd_rows, allr = [], [], [], [], [], [], []
    keyed = {}
    for o in res:
        m = o["meta"]
        inst_rows.append({**{k: m[k] for k in ("symbol", "track", "group", "tf", "n_bars")},
                          **_stats(o["runners"], o["n_valid"], o["n_inside"])})
        keyed.setdefault((m["tf"], m["track"], m["group"]), []).append(o)
        rr = o["runners"].copy()
        rr["symbol"] = m["symbol"]
        allr.append((m["tf"], m["track"], m["group"], rr))
    for (tf, tr, grp), os_ in sorted(keyed.items()):
        r = pd.concat([o["runners"] for o in os_], ignore_index=True)
        nv, ni = sum(o["n_valid"] for o in os_), sum(o["n_inside"] for o in os_)
        grp_rows.append({"tf": tf, "track": tr, "group": grp, "n_instruments": len(os_), **_stats(r, nv, ni)})
        # by year
        by = {}
        for o in os_:
            for y, n in o["bars_by_year"].items():
                by[y] = by.get(y, 0) + n
        r6 = r[r["size_atr"] >= MAIN]
        for y in sorted(by):
            ry = r6[r6["year"] == y]
            year_rows.append({"tf": tf, "track": tr, "group": grp, "year": y, "n_valid_bars": by[y],
                              "n_runners": len(ry), "runners_per_1000_bars": 1000.0 * len(ry) / by[y],
                              "share_up": float((ry["direction"] == 1).mean()) if len(ry) else np.nan})
        # tail shape
        n4 = int((r["size_atr"] >= 4.0).sum())
        for T in THRESHOLDS:
            n = int((r["size_atr"] >= T).sum())
            thr_rows.append({"tf": tf, "track": tr, "group": grp, "threshold_A": T, "n_runners": n,
                             "per_1000_bars": 1000.0 * n / nv, "share_of_4A_runners": n / n4 if n4 else np.nan})
        if tf == "H1":
            bh = sum(o["bars_hour"] for o in os_).astype(float)
            bw = sum(o["bars_weekday"] for o in os_).astype(float)
            sh = np.bincount(r6["hour"].astype(int), minlength=24).astype(float)
            sw = np.bincount(r6["weekday"].astype(int), minlength=7).astype(float)
            for h in range(24):
                hour_rows.append({"track": tr, "group": grp, "hour": h, "n_starts": int(sh[h]),
                                  "share_of_starts": sh[h] / sh.sum(), "share_of_bars": bh[h] / bh.sum(),
                                  "ratio": (sh[h] / sh.sum()) / (bh[h] / bh.sum()) if bh[h] else np.nan})
            for w in range(7):
                if bw[w] > 0:
                    wd_rows.append({"track": tr, "group": grp, "weekday": w, "n_starts": int(sw[w]),
                                    "share_of_starts": sw[w] / sw.sum(), "share_of_bars": bw[w] / bw.sum(),
                                    "ratio": (sw[w] / sw.sum()) / (bw[w] / bw.sum())})
    ctx.table(pd.DataFrame(grp_rows), "a1_group.csv")
    ctx.table(pd.DataFrame(inst_rows), "a1_instrument.csv")
    ctx.table(pd.DataFrame(year_rows), "a1_by_year.csv")
    ctx.table(pd.DataFrame(thr_rows), "a1_thresholds.csv")
    ctx.table(pd.DataFrame(hour_rows), "a1_h1_hour_of_day.csv")
    ctx.table(pd.DataFrame(wd_rows), "a1_h1_weekday.csv")
    C.write_errors(ctx)
    _figure(ctx, allr)
    return ctx.finish()


def _figure(ctx, allr):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.4), sharey=True)
    xs = np.linspace(4, 20, 81)
    for ax, tf in zip(axs, C.TFS):
        pool = {}
        for tf_, tr, grp, rr in allr:
            if tf_ == tf:
                pool.setdefault("%s:%s" % (tr, grp), []).append(rr["size_atr"].to_numpy())
        for k, v in sorted(pool.items()):
            s = np.concatenate(v)
            if len(s) < 50:
                continue
            ax.plot(xs, [(s >= x).mean() for x in xs], lw=1.2, label="%s (n=%d)" % (k, len(s)))
        ax.set_yscale("log")
        ax.set_title("%s: share of 4A+ runners reaching size x" % tf, fontsize=9)
        ax.set_xlabel("runner size (A)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=6)
    axs[0].set_ylabel("share of runners of size >= 4A (log)")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    ctx.figure(fig, "a1_runner_size_tail.png")
    plt.close(fig)


def main():
    ctx = C.Ctx("A1", "research/p3_atlas/a1_runners.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
