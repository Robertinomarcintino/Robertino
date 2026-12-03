# -*- coding: utf-8 -*-
"""A9 part 1: what a break does to an open position. H1 bars, every instrument of track long/recent that is not a
duplicate contract (NO affordability filter), D-031 history start.

For every break (step > 1 h: daily <= 6 h, overnight <= 30 h, weekend/holiday > 30 h): gap = (open of the first bar
after - close of the last bar before) / A, A = ATR(20) Wilder at the last bar before. Signed by a position held over
the break:
  long        +1 (drift of the market)
  trend20     sign of close[b] - close[b-20]   (b = last bar before the break; zero = no position)
  trend100    sign of close[b] - close[b-100]
  winning     trend100 direction and direction * (close[b] - close[b-32]) >= 2 A  (at least 2 A in profit against
              the price 32 bars earlier)
Reported: n, mean, sd, p1, p5, p95, share worse than -1 A and -2 A, by group and break class, overall and in both
halves of each instrument's own discovery period (midpoint in time)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_weekend import wk_common as W  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

KINDS = ("long", "trend20", "trend100", "winning")
NAMED = ("EURUSD", "XAUUSD", "US500", "GER40")


def signed_gaps(c, j, gap, a):
    """{kind: (signed gap in A, valid index into breaks)} for breaks at j (first bar after)."""
    b = j - 1
    out = {"long": (gap, np.arange(len(j)))}
    for nm, k in (("trend20", 20), ("trend100", 100)):
        ok = b - k >= 0
        s = np.zeros(len(j))
        s[ok] = np.sign(c[b[ok]] - c[b[ok] - k])
        idx = np.nonzero(s != 0)[0]
        out[nm] = (gap[idx] * s[idx], idx)
    ok = b - 100 >= 0
    s = np.zeros(len(j))
    s[ok] = np.sign(c[b[ok]] - c[b[ok] - 100])
    ok32 = b - 32 >= 0
    prof = np.full(len(j), -np.inf)
    prof[ok32] = s[ok32] * (c[b[ok32]] - c[b[ok32] - 32]) / a[ok32]
    idx = np.nonzero((s != 0) & (prof >= 2.0))[0]
    out["winning"] = (gap[idx] * s[idx], idx)
    return out


def worker(row):
    u = W.load_unit(row["file_name"], "H1")
    t = u["time"].to_numpy(np.int64)
    o, c = u["open"].to_numpy(np.float64), u["close"].to_numpy(np.float64)
    A = atr_wilder(u)
    j, cls, a = W.break_events(t, A)
    gap = (o[j] - c[j - 1]) / a
    half = W.half_of(t[j], t[0], t[-1])
    sg = signed_gaps(c, j, gap, a)
    data = {}
    for k, (g, idx) in sg.items():
        for cl in (0, 1, 2):
            m = cls[idx] == cl
            data[(cl, k)] = (g[m].astype(np.float32), half[idx][m])
    return {"meta": {"symbol": row["symbol"], "track": row["track"], "group": row["group"], "n_bars": int(len(u)),
                     "t_first": int(t[0]), "t_last": int(t[-1])}, "data": data,
            "years": (t[-1] - t[0]) / (365.25 * 86400), "n_breaks": [int((cls == k).sum()) for k in (0, 1, 2)]}


def stats(g) -> dict:
    g = np.asarray(g, np.float64)
    n = len(g)
    if n == 0:
        return {"n_breaks": 0}
    p = np.percentile(g, [1, 5, 50, 95])
    return {"n_breaks": n, "mean": g.mean(), "sd": g.std(ddof=1) if n > 1 else np.nan, "p01": p[0], "p05": p[1],
            "p50": p[2], "p95": p[3], "share_lt_m1": (g < -1).mean(), "share_lt_m2": (g < -2).mean()}


def run(ctx: W.WCtx, rows=None, nproc=2):
    rows = rows if rows is not None else W.universe_rows().to_dict("records")
    raw = C.pool_map(worker, rows, nproc)
    res = []
    for r, row in zip(raw, rows):
        if isinstance(r, dict) and "error" in r:
            ctx.errors.append({"tf": "H1", "track": row["track"], "group": row["group"], "symbol": row["symbol"],
                               "error": r["error"]})
        else:
            res.append(r)
    ctx.set_range(min(r["meta"]["t_first"] for r in res), max(r["meta"]["t_last"] for r in res))
    out, named, inst_rows = [], [], []
    groups = {}
    for r in res:
        groups.setdefault((r["meta"]["track"], r["meta"]["group"]), []).append(r)
    for (tr, grp), rs in sorted(groups.items()):
        for cl in (0, 1, 2):
            for k in KINDS:
                g = np.concatenate([x["data"][(cl, k)][0] for x in rs])
                h = np.concatenate([x["data"][(cl, k)][1] for x in rs])
                for hn, m in (("all", np.ones(len(g), bool)), ("first_half", h == 0), ("second_half", h == 1)):
                    s = stats(g[m])
                    if s["n_breaks"] == 0:
                        continue
                    n_instr = sum(1 for x in rs if len(x["data"][(cl, k)][0]))
                    out.append({"track": tr, "group": grp, "break_class": W.CLASS_NAMES[cl], "kind": k, "half": hn,
                                "n_instruments": n_instr, **s})
    for r in res:
        m = r["meta"]
        for cl in (0, 1, 2):
            g = r["data"][(cl, "long")][0]
            if len(g):
                inst_rows.append({"symbol": m["symbol"], "track": m["track"], "group": m["group"],
                                  "break_class": W.CLASS_NAMES[cl], "breaks_per_year": len(g) / max(r["years"], 1e-9),
                                  **stats(g)})
        if m["symbol"] in NAMED:
            for cl in (0, 1, 2):
                for k in KINDS:
                    g, h = r["data"][(cl, k)]
                    for hn, mm in (("all", np.ones(len(g), bool)), ("first_half", h == 0), ("second_half", h == 1)):
                        s = stats(g[mm])
                        if s["n_breaks"]:
                            named.append({"symbol": m["symbol"], "group": m["group"], "break_class": W.CLASS_NAMES[cl],
                                          "kind": k, "half": hn, **s})
    ctx.table(pd.DataFrame(out), "p1_gap_by_group.csv")
    ctx.table(pd.DataFrame(named), "p1_gap_named.csv")
    ctx.table(pd.DataFrame(inst_rows), "p1_gap_instrument_long.csv")
    ctx.table(pd.DataFrame([{**r["meta"], "years": r["years"], "n_daily": r["n_breaks"][0], "n_overnight": r["n_breaks"][1],
                             "n_weekend": r["n_breaks"][2]} for r in res]), "p1_instruments_used.csv")
    C.write_errors(ctx)
    ctx.table(W.dropped_24_table(), "dropped_24_symbols.csv")
    figure(ctx, groups)
    return ctx.finish({"n_instruments": len(res)})


def figure(ctx, groups):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    panels = [("fx_major_minor", "long"), ("index", "long")]
    labels = {"long": "long only", "trend20": "with the 20-bar trend", "winning": "winning trend position"}
    cols = {"long": "#4c78a8", "trend20": "#f58518", "winning": "#54a24b"}
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    bins = np.linspace(-4, 4, 161)
    for ax, (grp, tr) in zip(axes, panels):
        rs = groups.get((tr, grp), [])
        for k in ("long", "trend20", "winning"):
            g = np.concatenate([x["data"][(2, k)][0] for x in rs]) if rs else np.zeros(0)
            if len(g) == 0:
                continue
            s = stats(g)
            ax.hist(np.clip(g, -4, 4), bins=bins, histtype="step", density=True, color=cols[k], lw=1.5,
                    label="%s (n=%d, mean %.2f A, <-1 A: %.1f%%, <-2 A: %.1f%%)" % (labels[k], len(g), s["mean"],
                                                                              100 * s["share_lt_m1"], 100 * s["share_lt_m2"]))
        ax.axvline(-1, color="#999", ls=":"); ax.axvline(-2, color="#999", ls=":")
        ax.set_yscale("log")
        ax.set_xlabel("weekend gap signed by the position, in A (clipped at +-4)")
        ax.set_title("%s (%s track): weekend / holiday breaks" % (grp, tr))
        ax.legend(fontsize=7, loc="upper right")
    axes[0].set_ylabel("density (log scale)")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    ctx.figure(fig, "p1_gap_distribution_fx_index.png")
    plt.close(fig)


def main():
    ctx = W.WCtx("P1W", "research/p3_weekend/a9_part1_gaps.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
