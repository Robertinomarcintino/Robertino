# -*- coding: utf-8 -*-
"""A4 Time structure. Bar return in A = (close_t - close_{t-1}) / A_{t-1} (A known before the bar).
H1: hour of week (168 buckets) and weekday. D1: weekday and turn of month (first 3 / last 3 bars of the
calendar month / rest). Stability = correlation between the profile on the first and the second half of
each instrument's discovery period (group median over instruments). Flag = |t| > 3 of the signed mean
in BOTH halves with the same sign."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

PROFILES = {"H1": [("how", 168), ("weekday", 7)], "D1": [("weekday", 7), ("tom", 3)]}


def _bucket(kind, t):
    return {"how": C.hour_of_week, "weekday": C.weekday_of, "tom": C.tom_bucket}[kind](t)


def worker(task):
    tf, tr, grp, row = task
    u = C.load_unit(row["file_name"], tf)
    t = u["time"].to_numpy(np.int64)
    c = u["close"].to_numpy(np.float64)
    A = atr_wilder(u)
    ret = np.full(len(c), np.nan)
    with np.errstate(all="ignore"):
        ret[1:] = (c[1:] - c[:-1]) / A[:-1]
    ret[~np.isfinite(ret)] = np.nan
    half = C.half_index(t)
    o = {"meta": C.unit_meta(row, tf, tr, grp, u), "profiles": {}}
    for kind, nb in PROFILES[tf]:
        b = _bucket(kind, t)
        S = {}
        for h in (0, 1, 2):                       # 0 first half, 1 second half, 2 whole
            m = (half == h) if h < 2 else np.ones(len(t), bool)
            n, s, ss, sa = C.bucket_sums(np.where(m, b, -1), ret, nb)
            S[h] = (n, s, ss, sa)
        with np.errstate(all="ignore"):
            mabs = [S[h][3] / S[h][0] for h in (0, 1)]
            msig = [S[h][1] / S[h][0] for h in (0, 1)]
        t1 = C.t_from_sums(*S[0][:3])
        t2 = C.t_from_sums(*S[1][:3])
        o["profiles"][kind] = {"sums": S, "corr_abs": C.corr_or_nan(*mabs), "corr_signed": C.corr_or_nan(*msig),
                               "flag": C.flag_both_halves(t1, t2)}
    return o


def run(ctx: C.Ctx, tasks=None):
    tasks = tasks or [t for t in C.all_tasks(("H1", "D1"))]
    res = C.collect(C.pool_map(worker, tasks), tasks, ctx)
    ctx.set_range(*C.range_of(res))
    keyed = {}
    for o in res:
        m = o["meta"]
        keyed.setdefault((m["tf"], m["track"], m["group"]), []).append(o)
    prof_rows, stab_rows = [], []
    for (tf, tr, g), os_ in sorted(keyed.items()):
        for kind, nb in PROFILES[tf]:
            P = [o["profiles"][kind] for o in os_]
            tot = {h: [sum(p["sums"][h][k] for p in P) for k in range(4)] for h in (0, 1, 2)}
            t1 = C.t_from_sums(*tot[0][:3])
            t2 = C.t_from_sums(*tot[1][:3])
            flag = C.flag_both_halves(t1, t2)
            with np.errstate(all="ignore"):
                imean_abs = np.vstack([p["sums"][2][3] / p["sums"][2][0] for p in P])
                imean_sig = np.vstack([p["sums"][2][1] / p["sums"][2][0] for p in P])
            nflag = np.sum([p["flag"] for p in P], axis=0)
            for k in range(nb):
                prof_rows.append({"tf": tf, "track": tr, "group": g, "profile": kind, "bucket": k,
                                  "n_instruments": len(P), "n_obs": int(tot[2][0][k]),
                                  "median_abs_A": float(np.nanmedian(imean_abs[:, k])) if np.isfinite(imean_abs[:, k]).any() else np.nan,
                                  "median_signed_A": float(np.nanmedian(imean_sig[:, k])) if np.isfinite(imean_sig[:, k]).any() else np.nan,
                                  "pooled_t_half1": t1[k], "pooled_t_half2": t2[k], "flag_pooled": bool(flag[k]),
                                  "n_instr_flagged": int(nflag[k])})
            for stat in ("abs", "signed"):
                v = np.array([p["corr_" + stat] for p in P], float)
                v = v[np.isfinite(v)]
                stab_rows.append({"tf": tf, "track": tr, "group": g, "profile": kind, "statistic": stat,
                                  "n_instruments": len(v),
                                  "median_corr_halves": float(np.median(v)) if len(v) else np.nan,
                                  "q25": float(np.quantile(v, .25)) if len(v) else np.nan,
                                  "q75": float(np.quantile(v, .75)) if len(v) else np.nan})
    prof = pd.DataFrame(prof_rows)
    ctx.table(prof, "a4_profiles.csv")
    ctx.table(pd.DataFrame(stab_rows), "a4_stability.csv")
    ctx.table(prof[prof["flag_pooled"] | (prof["n_instr_flagged"] > 0)], "a4_flags.csv")
    C.write_errors(ctx)
    _figure(ctx, prof)
    return ctx.finish()


def _figure(ctx, prof):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = prof[(prof["tf"] == "H1") & (prof["profile"] == "how") & prof["group"].isin(["fx_major_minor", "fx_cross"])]
    fig, axs = plt.subplots(2, 1, figsize=(12, 6.4), sharex=True)
    for g, x in d.groupby("group"):
        axs[0].plot(x["bucket"], x["median_abs_A"], lw=1.1, label=g)
        axs[1].plot(x["bucket"], x["median_signed_A"], lw=1.1, label=g)
    for ax, t in zip(axs, ("median across pairs of mean |bar return| in A", "median across pairs of mean signed bar return in A")):
        ax.set_ylabel(t, fontsize=8)
        ax.grid(alpha=0.3)
        for k in range(0, 169, 24):
            ax.axvline(k, color="grey", lw=0.5)
    axs[1].set_xlabel("hour of week (0 = Monday 00:00 server time; one vertical line per day)")
    axs[0].legend(fontsize=8)
    axs[0].set_title("A4 H1 profile by hour of week, FX groups (long track, discovery)", fontsize=9)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    ctx.figure(fig, "a4_h1_hour_of_week_fx.png")
    plt.close(fig)


def main():
    ctx = C.Ctx("A4", "research/p3_atlas/a4_time.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
