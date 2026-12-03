# -*- coding: utf-8 -*-
"""Diagnostic D4 (descriptive; no variant, nothing in the registry, not counted in N): are the zero-cost losses of the breakout
stop-entry families (I9, I10, I13) on H1 real or an artefact of intrabar ordering? Reads the cached zero-cost bars of the zero-cost run
(spread 0), changes no definition and no kernel behaviour.

    python research/p3_indicators/diag_breakout.py --source-run P3-0038 [--nproc 2]

D4a anatomy and two bounds (i) as run, (ii) optimistic: no exit in the fill bar. D4b order-free continuation after a touch of the N-bar
high / low and of comparison lines open +/- 0.5 A, 1.0 A. D4c shape of the breakout bar."""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import numba as nb
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import mining as M  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import core, stats  # noqa: E402
from research.p3_indicators import kernel as K, pipeline, signals as S  # noqa: E402

CELLS = [("H1", "long", "fx_major_minor"), ("H1", "long", "fx_cross"), ("H1", "long", "index")]
LINES = ["N20", "N55", "P0.5", "P1.0"]
KS = (0, 1, 4, 12, 24, 48)
FAMS = [("I9", "EC"), ("I10", "EC"), ("I13", "E1")]


# ------------------------------------------------------------------------------------------ event counting (tested)
def event_levels(o, h, l, A_prev, line):
    """(long_level, short_level): the touched level at bars with an event, NaN elsewhere.
    N<n>: long when open < P <= high with P = highest high of the previous n bars; short mirror (open > Q >= low, Q = lowest low).
    P<f>: P = open + f A (A of the previous bar) touched from below (high >= P); short mirror (low <= open - f A)."""
    o, h, l, A_prev = (np.asarray(x, float) for x in (o, h, l, A_prev))
    if line.startswith("N"):
        n = int(line[1:])
        P = pd.Series(h).shift(1).rolling(n, min_periods=n).max().to_numpy()
        Q = pd.Series(l).shift(1).rolling(n, min_periods=n).min().to_numpy()
        lg = np.where((o < P) & (P <= h), P, np.nan)
        sh = np.where((o > Q) & (Q >= l), Q, np.nan)
    else:
        f = float(line[1:])
        P, Q = o + f * A_prev, o - f * A_prev
        good = np.isfinite(A_prev) & (A_prev > 0)
        lg = np.where(good & (h >= P), P, np.nan)
        sh = np.where(good & (l <= Q), Q, np.nan)
    return lg, sh


def drop_repeats(level):
    """Skip events whose previous bar was also an event of the same side."""
    ev = np.isfinite(level)
    prev = np.concatenate(([False], ev[:-1]))
    return np.where(ev & ~prev, level, np.nan)


def moves(level, sign, c, A_prev, k):
    """Move from the level to close[i+k] in A, positive = continuation (sign +1 long, -1 short); NaN if no event or i+k beyond the data."""
    n = len(c)
    out = np.full(n, np.nan)
    if k < n:
        out[:n - k] = sign * (c[k:] - level[:n - k]) / A_prev[:n - k]
    ok = np.isfinite(level) & np.isfinite(A_prev) & (A_prev > 0)
    return np.where(ok, out, np.nan)


def breakout_bar_shape(level, sign, h, l, A_prev):
    """For event bars: (P - low)/A (long) or (high - Q)/A (short) and range/A."""
    dep = np.where(sign > 0, level - l, h - level) / A_prev
    rng = (h - l) / A_prev
    ok = np.isfinite(level) & np.isfinite(A_prev) & (A_prev > 0)
    return np.where(ok, dep, np.nan), np.where(ok, rng, np.nan)


@nb.njit(cache=True)
def reeval(o, h, l, c, ecl, ech, d, start, fill, stop0, tgt, max_bars, ec_on):
    """Optimistic bound: the position opened in bar ``start`` cannot exit in that bar; the stop is live from the next bar's open (a bar
    opening beyond it exits at the open); channel trail updated at the close of every bar including the fill bar. Returns exit price."""
    n = len(o)
    stop = stop0
    if ec_on:
        if d > 0:
            if ecl[start] == ecl[start] and ecl[start] > stop:
                stop = ecl[start]
        elif ech[start] == ech[start] and ech[start] < stop:
            stop = ech[start]
    kend = start + max_bars - 1
    k = start + 1
    while k <= kend and k < n:
        if d > 0:
            if o[k] <= stop:
                return o[k]
            if l[k] <= stop:
                return stop
            if tgt == tgt and h[k] >= tgt:
                return tgt
        else:
            if o[k] >= stop:
                return o[k]
            if h[k] >= stop:
                return stop
            if tgt == tgt and l[k] <= tgt:
                return tgt
        if k == kend:
            return c[k]
        if ec_on:
            if d > 0:
                if ecl[k] == ecl[k] and ecl[k] > stop:
                    stop = ecl[k]
            elif ech[k] == ech[k] and ech[k] < stop:
                stop = ech[k]
        k += 1
    return c[min(k, n - 1)]


def week_of(t):
    return M.week_index(np.asarray(t, np.int64))


def summ(vals, weeks):
    v = np.asarray(vals, float)
    if len(v) == 0:
        return {"n": 0, "mean": np.nan, "median": np.nan, "t_weekly": np.nan, "share_pos": np.nan}
    t, _, m = M.weekly_t_events(weeks, v)
    return {"n": int(len(v)), "mean": float(m), "median": float(np.median(v)), "t_weekly": t, "share_pos": float((v > 0).mean())}


# ------------------------------------------------------------------------------------------ per cell worker
def cell_worker(task):
    tf, track, group, raw, names, bnd = task["tf"], task["track"], task["group"], task["raw"], task["names"], task["boundary"]
    core.warmup()
    d = pipeline.cell_dir(raw, tf, track, group)
    a_rows = []                                  # D4a trade-level arrays per family
    tr = {f: {"part": [], "side": [], "in_fill": [], "reason": [], "r1": [], "r2": [], "week": []} for f in FAMS}
    ev = {}                                      # (part, side, rule, line, k) -> ([weeks], [vals])
    shp = {}                                     # (part, side, rule, line) -> list of [dep, rng]
    tmin, tmax = 1 << 62, 0
    for nm in names:
        with np.load(d / (nm + ".unit.npz")) as z:
            u = {k: z[k] for k in ("t", "o", "h", "l", "c", "A", "sp", "ok", "swh", "swl")}
        t, o, h, l, c, A = u["t"], u["o"], u["h"], u["l"], u["c"], u["A"]
        assert not u["sp"].any(), "units are not zero-cost"
        tmin, tmax = min(tmin, int(t[0])), max(tmax, int(t[-1]))
        n = len(t)
        frame = pd.DataFrame({"time": t, "open": o, "high": h, "low": l, "close": c})
        # ---- D4a
        for fam, ex in FAMS:
            sg = S.build(frame, tf, fam)
            sa = K.signal_arrays(sg)
            ecl = ech = None
            if fam in S.EC_K:
                ecl, ech = K.channel(l, h, S.EC_K[fam])
            res = K.run_arrays(o, h, l, c, u["sp"], u["ok"], u["swh"], u["swl"], sa, K.EXITS[ex], ecl, ech)
            tk = np.nonzero(res.status == core.ST_OK)[0]
            if not len(tk):
                continue
            side = sa["side"][tk]
            dist, fill = res.dist[tk], res.fill[tk]
            r1 = side * (res.exit_px[tk] - fill) / dist
            ie, ix = res.i_ent[tk], res.i_exit[tk]
            infill = ix == ie
            r2 = r1.copy()
            for q in np.nonzero(infill)[0]:
                px = reeval(o, h, l, c, ecl if ecl is not None else np.full(n, np.nan), ech if ech is not None else np.full(n, np.nan),
                            int(side[q]), int(ie[q]), float(fill[q]), float(res.stop0[tk][q]), float(res.tgt_px[tk][q]),
                            int(K.EXITS[ex].max_bars), bool(K.EXITS[ex].ec))
                r2[q] = side[q] * (px - fill[q]) / dist[q]
            te = t[ie]
            x = tr[(fam, ex)]
            x["part"].append((te >= bnd).astype(np.int8))
            x["side"].append(side.astype(np.int8))
            x["in_fill"].append(infill)
            x["reason"].append(res.reason[tk].astype(np.int8))
            x["r1"].append(r1)
            x["r2"].append(r2)
            x["week"].append(week_of(te))
        # ---- D4b / D4c
        Ap = np.concatenate(([np.nan], A[:-1]))
        wk = week_of(t)
        part = (t >= bnd).astype(np.int8)
        for line in LINES:
            lg0, sh0 = event_levels(o, h, l, Ap, line)
            for rule, (lg, sh) in (("all", (lg0, sh0)), ("skip_repeat", (drop_repeats(lg0), drop_repeats(sh0)))):
                for side, lv, sgn in (("long", lg, 1), ("short", sh, -1)):
                    for k in KS:
                        mv = moves(lv, sgn, c, Ap, k)
                        good = np.isfinite(mv)
                        for p in (0, 1):
                            m = good & (part == p)
                            for sd in (side, "pooled"):
                                key = (p, sd, rule, line, k)
                                e = ev.setdefault(key, ([], []))
                                e[0].append(wk[m])
                                e[1].append(mv[m])
                    if line.startswith("N"):
                        dep, rng = breakout_bar_shape(lv, sgn, h, l, Ap)
                        good = np.isfinite(dep)
                        for p in (0, 1):
                            m = good & (part == p)
                            for sd in (side, "pooled"):
                                shp.setdefault((p, sd, rule, line), []).append(np.column_stack([dep[m], rng[m]]))
    rows_a = []
    for (fam, ex), x in tr.items():
        if not x["part"]:
            continue
        cat = {k: np.concatenate(v) for k, v in x.items()}
        for p in (0, 1):
            m = cat["part"] == p
            if not m.any():
                continue
            wk_, r1, r2, inf, rs = cat["week"][m], cat["r1"][m], cat["r2"][m], cat["in_fill"][m], cat["reason"][m]
            row = {"tf": tf, "cell": "%s:%s" % (track, group), "part": "AB"[p], "family": fam, "exit": ex, "n_trades": int(m.sum()),
                   "share_exit_in_fill_bar": float(inf.mean())}
            for q, nmr in enumerate(core.REASON_NAMES):
                if q:
                    row["share_fillbar_" + nmr.replace("-", "_")] = float(((rs == q) & inf).mean())
            row["mean_r_fill_bar_exits"] = float(r1[inf].mean()) if inf.any() else np.nan
            row["mean_r_other_trades"] = float(r1[~inf].mean()) if (~inf).any() else np.nan
            for tag, r in (("i_as_run", r1), ("ii_optimistic", r2)):
                s_ = summ(r, wk_)
                row["n_" + tag], row["mean_r_" + tag], row["t_weekly_" + tag] = s_["n"], s_["mean"], s_["t_weekly"]
            row["mean_r_fill_bar_exits_optimistic"] = float(r2[inf].mean()) if inf.any() else np.nan
            rows_a.append(row)
    rows_b = []
    for (p, sd, rule, line, k), (ws, vs) in ev.items():
        s_ = summ(np.concatenate(vs), np.concatenate(ws))
        rows_b.append({"tf": tf, "cell": "%s:%s" % (track, group), "part": "AB"[p], "side": sd, "rule": rule, "line": line, "k": k, **s_})
    rows_c = []
    for (p, sd, rule, line), v in shp.items():
        a = np.vstack(v)
        dep, rng = a[:, 0], a[:, 1]
        rows_c.append({"tf": tf, "cell": "%s:%s" % (track, group), "part": "AB"[p], "side": sd, "rule": rule, "line": line, "n_events": int(len(dep)),
                       "share_low_le_P_minus_2A": float((dep >= 2).mean()) if len(dep) else np.nan,
                       "share_low_le_P_minus_1A": float((dep >= 1).mean()) if len(dep) else np.nan,
                       "median_depth_A": float(np.median(dep)) if len(dep) else np.nan,
                       "median_range_A": float(np.median(rng)) if len(rng) else np.nan})
    return {"a": rows_a, "b": rows_b, "c": rows_c, "t0": tmin, "t1": tmax}


def md(df, cols, fmt=None):
    fmt = fmt or {}
    f = lambda c, v: fmt[c](v) if c in fmt else str(v)          # noqa: E731
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df[cols].itertuples(index=False):
        lines.append("| " + " | ".join(f(c, v) for c, v in zip(cols, r)) + " |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-run", default="P3-0038")
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--runs-root", default=None)
    a = ap.parse_args(argv)
    t0 = time.time()
    out = Path(a.out)
    tabs = out / "tables"
    cells = pd.read_csv(tabs / "i_cells.csv", comment="#")
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script="research/p3_indicators/diag_breakout.py", args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT,
                         runs_root=a.runs_root)
    run["study"] = "S3f-breakout-diagnostic-D4"
    run["source_run"] = a.source_run
    raw = (Path(a.runs_root) if a.runs_root else MT5 / "runs") / a.source_run / "raw"
    tasks = []
    for tf, track, group in CELLS:
        d = pipeline.cell_dir(raw, tf, track, group)
        names = sorted(p.name.replace(".unit.npz", "") for p in d.glob("*.unit.npz"))
        b = int(cells[(cells.tf == tf) & (cells.track == track) & (cells.group == group)].boundary_epoch.iloc[0])
        tasks.append({"tf": tf, "track": track, "group": group, "raw": str(raw), "names": names, "boundary": b})
    res = C.pool_map(cell_worker, tasks, nproc=a.nproc)
    for r in res:
        if "error" in r:
            raise RuntimeError(r["error"])
    date_range = "%s .. %s (discovery)" % (dl.epoch_text(min(r["t0"] for r in res), True), dl.epoch_text(max(r["t1"] for r in res), True))
    footer = (runlog.figure_footer(run.run_id, dh, date_range) + " | zero cost (spread 0, commission 0), diagnostic, not counted | bars cached by %s" % a.source_run)
    outputs = []

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer)
        outputs.append(str(p))

    A_ = pd.DataFrame([x for r in res for x in r["a"]])
    B_ = pd.DataFrame([x for r in res for x in r["b"]])
    C_ = pd.DataFrame([x for r in res for x in r["c"]])
    table(A_, "d4a_anatomy.csv")
    table(B_, "d4b_continuation.csv.gz")
    table(C_, "d4c_breakout_bar.csv")
    sec = section(A_, B_, C_, run.run_id, footer)
    fp = out / "findings.md"
    txt = fp.read_text(encoding="utf-8")
    key = "\n## Are breakout losses at zero cost real?"
    if key in txt:
        txt = txt[:txt.index(key)]
    fp.write_text(txt.rstrip("\n") + "\n" + sec, encoding="utf-8")
    outputs.append(str(fp))
    runlog.finish_run(run, outputs, "ok", notes={"wall_seconds": round(time.time() - t0, 1), "source_run": a.source_run, "diagnostic": True,
                                                 "registry": None, "note": "descriptive diagnostic; no variant, not counted in N"})
    print("RESULT %s D4 done %.0fs" % (run.run_id, time.time() - t0))
    return run.run_id


def section(A_, B_, C_, rid, footer):
    f3 = lambda x: "n/a" if not np.isfinite(x) else "%+.3f" % x          # noqa: E731
    f2 = lambda x: "n/a" if not np.isfinite(x) else "%.2f" % x           # noqa: E731
    pc = lambda x: "n/a" if not np.isfinite(x) else "%.1f%%" % (100 * x)  # noqa: E731
    cell = "long:fx_major_minor"
    L = ["\n## Are breakout losses at zero cost real?\n",
         "Diagnostic run %s (descriptive, zero cost, not counted, no variant). Footer: `%s`. Tables below are H1 %s; all three cells (fx_major_minor, fx_cross, index) "
         "are in `tables/d4a_anatomy.csv`, `d4b_continuation.csv.gz`, `d4c_breakout_bar.csv`.\n" % (rid, footer, cell),
         "**D4a. Anatomy and bounds (I9, I10 exit EC; I13 exit E1; filter none).** (i) = as run; (ii) = no exit allowed in the fill bar.\n"]
    a = A_[A_["cell"] == cell]
    L.append(md(a, ["family", "exit", "part", "n_trades", "share_exit_in_fill_bar", "share_fillbar_stop", "mean_r_fill_bar_exits", "mean_r_other_trades",
                    "mean_r_i_as_run", "t_weekly_i_as_run", "mean_r_ii_optimistic", "t_weekly_ii_optimistic", "n_ii_optimistic"],
                {"share_exit_in_fill_bar": pc, "share_fillbar_stop": pc, "mean_r_fill_bar_exits": f3, "mean_r_other_trades": f3, "mean_r_i_as_run": f3,
                 "t_weekly_i_as_run": f2, "mean_r_ii_optimistic": f3, "t_weekly_ii_optimistic": f2}))
    L.append("\n**D4b. Move from the touched level to the close of bar i+k, in A (positive = continuation), pooled sides, event repeats skipped.**\n")
    b = B_[(B_["cell"] == cell) & (B_["side"] == "pooled") & (B_["rule"] == "skip_repeat") & (B_["k"].isin([0, 4, 24, 48]))]
    L.append(md(b.sort_values(["line", "part", "k"]), ["line", "part", "k", "n", "mean", "median", "t_weekly", "share_pos"],
                {"mean": f3, "median": f3, "t_weekly": f2, "share_pos": pc}))
    L.append("\nAll k (0, 1, 4, 12, 24, 48), long and short separately and both repeat rules are in `tables/d4b_continuation.csv.gz`.\n")
    L.append("**D4c. The breakout bar itself (pooled sides, all events).**\n")
    c = C_[(C_["cell"] == cell) & (C_["side"] == "pooled") & (C_["rule"] == "all")]
    L.append(md(c.sort_values(["line", "part"]), ["line", "part", "n_events", "share_low_le_P_minus_2A", "share_low_le_P_minus_1A", "median_depth_A", "median_range_A"],
                {"share_low_le_P_minus_2A": pc, "share_low_le_P_minus_1A": pc, "median_depth_A": f2, "median_range_A": f2}))
    L.append("\nCONCLUSION_PLACEHOLDER\n")
    return "\n".join(L)


if __name__ == "__main__":
    main()
