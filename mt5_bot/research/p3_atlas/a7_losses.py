# -*- coding: utf-8 -*-
"""A7 Anatomy of losses. Every bar, both directions, entry at the next open with the measured spread and
commission, effectively no stop (stop_atr = 50) and a time exit after 32 or 128 bars. Result and
excursions are converted from R (= 50 A) to units of A. Winner: result > +1 A, loser: < -1 A, else flat
(results are net of costs). Whether a trade is a winner is known only at its end: description, not a rule.
MAE counts the exit bar fully; MFE ignores a stop bar (none expected here)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from sim.features import atr_wilder  # noqa: E402
from sim.outcomes import ExitRule, outcomes_for_bars, REASON_STOP  # noqa: E402

STOP_A = 50.0
EXITS = (32, 128)
STOPS_TESTED = (1.0, 1.5, 2.0, 3.0)


def worker(task):
    tf, tr, grp, row = task
    sym = row["symbol"]
    u = C.load_unit(row["file_name"], tf)
    st, _ = C.cost_tables()
    comm, _k = C.commission_price_table(sym)
    A = atr_wilder(u)
    o = {"meta": C.unit_meta(row, tf, tr, grp, u), "exits": {}}
    for T in EXITS:
        oc = outcomes_for_bars(u, ExitRule(STOP_A, T, name="S50_T%d" % T), symbol=sym, spread_table=st,
                               commission_table=comm, atr=A)
        e = {"win_mae": [], "lose_mfe": [], "n": 0, "n_win": 0, "n_lose": 0, "n_flat": 0, "n_stop50": 0,
             "lose_stopped": np.zeros(len(STOPS_TESTED))}
        for res in (oc.long, oc.short):
            m = np.isfinite(res.r)
            rA = res.r[m] * STOP_A
            mae, mfe = res.mae_r[m] * STOP_A, res.mfe_r[m] * STOP_A
            w, l = rA > 1.0, rA < -1.0
            e["n"] += int(m.sum())
            e["n_win"] += int(w.sum())
            e["n_lose"] += int(l.sum())
            e["n_flat"] += int((~w & ~l).sum())
            e["n_stop50"] += int((res.exit_reason[m] == REASON_STOP).sum())
            e["win_mae"].append(mae[w].astype(np.float32))
            e["lose_mfe"].append(mfe[l].astype(np.float32))
            e["lose_stopped"] += np.array([(mae[l] >= s).sum() for s in STOPS_TESTED], float)
        e["win_mae"] = np.concatenate(e["win_mae"])
        e["lose_mfe"] = np.concatenate(e["lose_mfe"])
        o["exits"][T] = e
    return o


def run(ctx: C.Ctx, tasks=None):
    tasks = tasks or C.all_tasks()
    tasks = sorted(tasks, key=lambda x: {"H1": 0, "H4": 1, "D1": 2}[x[0]])
    res = C.collect(C.pool_map(worker, tasks), tasks, ctx)
    ctx.set_range(*C.range_of(res))
    keyed = {}
    for o in res:
        m = o["meta"]
        keyed.setdefault((m["tf"], m["track"], m["group"]), []).append(o)
    rows = []
    for (tf, tr, g), os_ in sorted(keyed.items()):
        for T in EXITS:
            E = [o["exits"][T] for o in os_]
            wm = np.concatenate([e["win_mae"] for e in E])
            lf = np.concatenate([e["lose_mfe"] for e in E])
            n = sum(e["n"] for e in E)
            r = {"tf": tf, "track": tr, "group": g, "time_exit_bars": T, "n_instruments": len(os_), "n_trades": n,
                 "share_winners": sum(e["n_win"] for e in E) / n, "share_losers": sum(e["n_lose"] for e in E) / n,
                 "share_flat": sum(e["n_flat"] for e in E) / n,
                 "share_hit_50A_stop": sum(e["n_stop50"] for e in E) / n}
            for k, v in C.quartiles(wm).items():
                r["win_mae_" + k] = v
            for k, v in C.quartiles(lf).items():
                r["lose_mfe_" + k] = v
            for s in STOPS_TESTED:
                r["winners_stopped_at_%gA" % s] = float((wm >= s).mean()) if len(wm) else np.nan
            ls = sum(e["lose_stopped"] for e in E)
            for s, v in zip(STOPS_TESTED, ls):
                r["losers_cut_at_%gA" % s] = float(v / len(lf)) if len(lf) else np.nan
            r["n_winners"], r["n_losers"] = len(wm), len(lf)
            rows.append(r)
    df = pd.DataFrame(rows)
    ctx.table(df, "a7_group.csv")
    C.write_errors(ctx)
    _figure(ctx, df)
    return ctx.finish()


def _figure(ctx, df):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.4), sharey=True)
    for ax, tf in zip(axs, C.TFS):
        d = df[(df.tf == tf) & (df.time_exit_bars == 32)]
        for _, r in d.iterrows():
            if r["n_trades"] < 2000:
                continue
            ax.plot(STOPS_TESTED, [r["winners_stopped_at_%gA" % s] for s in STOPS_TESTED], marker="o", ms=3, lw=1,
                    label="%s:%s" % (r["track"], r["group"]))
        ax.set_title("%s, 32-bar exit: share of eventual winners stopped out" % tf, fontsize=8)
        ax.set_xlabel("stop distance (A)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=6)
    axs[0].set_ylabel("share of winners with MAE >= stop")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    ctx.figure(fig, "a7_winners_stopped_out.png")
    plt.close(fig)


def main():
    ctx = C.Ctx("A7", "research/p3_atlas/a7_losses.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
