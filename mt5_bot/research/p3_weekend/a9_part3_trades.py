# -*- coding: utf-8 -*-
"""A9 part 3: whole trades with three ways of handling weekends (HOLD / FLAT / REENTER) on Y1 entries and on 100
sets of random entries, exit CH3. Cells: H1 long track, H4 long and recent (>= 5 affordable instruments).
Definitions: library/00_phase3_programme.md section 2b (fixed); conventions of the simulator: wk_sim.py."""
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_atlas import y_yardsticks as Y  # noqa: E402
from research.p3_weekend import wk_common as W  # noqa: E402
from research.p3_weekend import wk_sim as S  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

N_SETS = 100
NW = 2800                         # week index capacity (discovery ends 2021: index ~2714)
LT = -1.2
VARS = S.VARIANTS
V = len(VARS)
CELL_ORDER = {"H1": 0, "H4": 1}


def build_inst(row, tf):
    sym = row["symbol"]
    u = W.load_unit(row["file_name"], tf)
    st, _ = C.cost_tables()
    hourly, ov = W.hourly_table(st, sym)
    t = u["time"].to_numpy(np.int64)
    pts, ok = W.effective_spread(hourly, ov, t, tf)
    sp = pts * st.points[sym]
    comm, known = C.commission_price_table(sym)
    inst = S.Inst(t, u["open"], u["high"], u["low"], u["close"], sp, atr_wilder(u), ok, comm[sym],
                  W.break_ends(t), sym)
    return u, inst, known


def hold_crosscheck(symbol, tf):
    """Own HOLD (skip_unok=False, so every bar) against the outcome library's CH3 on the same arrays: R and bars held."""
    from sim.outcomes import STANDARD_EXITS, simulate_outcomes
    g = W.filtered_universe()
    row = g[g["symbol"] == symbol].iloc[0].to_dict()
    u, inst, _ = build_inst(row, tf)
    full = S.hold_full(inst, skip_unok=False)
    ref = simulate_outcomes(u["open"].to_numpy(), u["high"].to_numpy(), u["low"].to_numpy(), u["close"].to_numpy(),
                            inst.A, inst.sp, STANDARD_EXITS["CH3"], inst.comm, None, inst.t, symbol)
    out = {"symbol": symbol, "tf": tf, "n_bars": inst.n, "n_compared": 0, "max_abs_dr": 0.0, "max_abs_dbars": 0.0,
           "nan_pattern_equal": True}
    for dv, oc in ((1, ref.long), (-1, ref.short)):
        r, bh = full[dv]
        out["nan_pattern_equal"] &= bool((np.isnan(r) == np.isnan(oc.r)).all())
        m = np.isfinite(r) & np.isfinite(oc.r)
        out["n_compared"] += int(m.sum())
        out["max_abs_dr"] = max(out["max_abs_dr"], float(np.abs(r[m] - oc.r[m]).max()))
        out["max_abs_dbars"] = max(out["max_abs_dbars"], float(np.abs(bh[m] - oc.bars_held[m]).max()))
    return out


class Acc:
    """Sums over signals for S sets (set 0 = Y1, 1.. = random) x V variants."""

    def __init__(self, n_sets):
        z = lambda *s: np.zeros(s)  # noqa: E731
        self.S = n_sets
        self.n = z(n_sets); self.met = z(n_sets)
        self.sumr, self.pos, self.neg = z(n_sets, V), z(n_sets, V), z(n_sets, V)
        self.wins, self.losses = z(n_sets, V), z(n_sets, V)
        self.minr = np.full((n_sets, V), np.inf)
        self.legs, self.lt, self.gapl = z(n_sets, V), z(n_sets, V), z(n_sets, V)
        self.wk_d = z(n_sets, V - 1, NW)          # weekly sums of (variant - HOLD) per signal, variants 1..V-1
        self.wk_n = z(n_sets, NW)

    def add(self, sset, week, res: dict):
        """sset: set id per signal; week: week index per signal; res: {variant: run_variant dict}."""
        S_, m = self.S, len(sset)
        if m == 0:
            return
        self.n += np.bincount(sset, minlength=S_)
        self.met += np.bincount(sset, weights=res["FLAT"]["met"].astype(float), minlength=S_)
        base = res["HOLD"]["total"]
        key = sset * NW + week
        self.wk_n += np.bincount(key, minlength=S_ * NW).reshape(S_, NW)
        for v, name in enumerate(VARS):
            tot = res[name]["total"]
            self.sumr[:, v] += np.bincount(sset, weights=tot, minlength=S_)
            self.pos[:, v] += np.bincount(sset, weights=np.maximum(tot, 0), minlength=S_)
            self.neg[:, v] += np.bincount(sset, weights=np.minimum(tot, 0), minlength=S_)
            self.wins[:, v] += np.bincount(sset, weights=(tot > 0).astype(float), minlength=S_)
            self.losses[:, v] += np.bincount(sset, weights=(tot < 0).astype(float), minlength=S_)
            mn = np.full(S_, np.inf)
            np.minimum.at(mn, sset, tot)
            self.minr[:, v] = np.minimum(self.minr[:, v], mn)
            ls = sset[res[name]["leg_sid"]]
            lr = res[name]["leg_r"]
            self.legs[:, v] += np.bincount(ls, minlength=S_)
            self.lt[:, v] += np.bincount(ls, weights=(lr < LT).astype(float), minlength=S_)
            self.gapl[:, v] += np.bincount(ls, weights=res[name]["leg_gap"].astype(float), minlength=S_)
            if v:
                self.wk_d[:, v - 1] += np.bincount(key, weights=tot - base, minlength=S_ * NW).reshape(S_, NW)

    def merge(self, o: "Acc"):
        for k in ("n", "met", "sumr", "pos", "neg", "wins", "losses", "legs", "lt", "gapl", "wk_d", "wk_n"):
            setattr(self, k, getattr(self, k) + getattr(o, k))
        self.minr = np.minimum(self.minr, o.minr)


def weekly_t(wk_d, wk_n):
    """t-statistic of the weekly sums of the paired difference: mean / (sd / sqrt(weeks)), weeks with >= 1 signal.
    wk_d: (S, NW), wk_n: (S, NW). Returns (t[S], weeks[S])."""
    t = np.full(wk_d.shape[0], np.nan)
    nw = np.zeros(wk_d.shape[0])
    for s in range(wk_d.shape[0]):
        w = wk_n[s] > 0
        x = wk_d[s][w]
        nw[s] = len(x)
        if len(x) > 2:
            sd = x.std(ddof=1)
            t[s] = x.mean() / (sd / np.sqrt(len(x))) if sd > 0 else np.nan
    return t, nw


def cell_stats(acc: Acc) -> dict:
    """Per set and variant statistics from the accumulators (arrays of shape (S, V))."""
    n = acc.n[:, None]
    with np.errstate(all="ignore"):
        out = {"n": acc.n, "share_met": acc.met / acc.n, "mean_r": acc.sumr / n,
               "pf": np.where(acc.neg < 0, acc.pos / -acc.neg, np.inf),
               "win_rate": acc.wins / n,
               "reward_risk": (acc.pos / acc.wins) / (-acc.neg / acc.losses),
               "worst": acc.minr, "legs_per_signal": acc.legs / n,
               "share_legs_lt": acc.lt / acc.legs, "share_legs_gap": acc.gapl / acc.legs}
    dm = np.full((acc.S, V), np.nan)
    tt = np.full((acc.S, V), np.nan)
    for v in range(1, V):
        dm[:, v] = acc.wk_d[:, v - 1].sum(axis=1) / acc.n
        tt[:, v], _ = weekly_t(acc.wk_d[:, v - 1], acc.wk_n)
    out["paired_mean"], out["paired_t"] = dm, tt
    out["n_weeks"] = (acc.wk_n > 0).sum(axis=1)
    return out


def cell_worker(task):
    tf, tr, grp, rows = task
    acc = Acc(1 + N_SETS)
    y1 = {"r": [[] for _ in VARS], "t": [], "dir": [], "sym": [], "met": []}
    inst_rows, errors = [], []
    t_first, t_last = None, None
    for row in rows:
        sym = row["symbol"]
        try:
            u, inst, known = build_inst(row, tf)
            full = S.hold_full(inst)
            ml, ms = Y.masks(u, C.STEP[tf])["Y1"]
            sig, d = S.y1_entries(inst, full, ml, ms)
            n_both = None
            # ---- batch: Y1 (set 0) + random sets
            rng = np.random.default_rng([W.SEED, zlib.crc32(("%s|%s" % (sym, tf)).encode())])
            n_long, n_short = int((d == 1).sum()), int((d == -1).sum())
            sigs, ds, ssets = [sig], [d], [np.zeros(len(sig), np.int64)]
            short_sets = 0
            if len(sig):
                for s in range(1, N_SETS + 1):
                    rr = S.random_entries(rng, full, n_long, n_short)
                    if rr is None:
                        short_sets += 1
                        continue
                    sigs.append(rr[0]); ds.append(rr[1]); ssets.append(np.full(len(rr[0]), s, np.int64))
            sig_all, d_all, set_all = np.concatenate(sigs), np.concatenate(ds), np.concatenate(ssets)
            res = {}
            for v in VARS:
                if v == "REENTER_SKIPWIDE" and tf != "H1":
                    res[v] = res["REENTER"]            # identical on H4 by construction
                else:
                    res[v] = S.run_variant(inst, sig_all, d_all, v)
            wk = W.week_index(inst.t[sig_all + 1])
            if len(wk) and wk.max() >= NW:
                raise ValueError("week index beyond capacity")
            acc.add(set_all, wk, res)
            m0 = set_all == 0
            for vi, v in enumerate(VARS):
                y1["r"][vi].append(res[v]["total"][m0])
            y1["t"].append(inst.t[sig + 1]); y1["dir"].append(d); y1["sym"] += [sym] * len(sig)
            y1["met"].append(res["FLAT"]["met"][m0])
            dg = res["REENTER"]["diag"]; dgs = res["REENTER_SKIPWIDE"]["diag"]
            hold0 = res["HOLD"]["total"][m0]
            inst_rows.append({"tf": tf, "track": tr, "group": grp, "symbol": sym, "n_bars": inst.n,
                              "entry_hour_ok_share": float(inst.ok.mean()), "commission_known": bool(known),
                              "y1_signals": int(len(sig)), "y1_long": n_long, "y1_short": n_short,
                              "y1_share_met_weekend": float(res["FLAT"]["met"][m0].mean()) if len(sig) else np.nan,
                              "y1_mean_r_hold": float(hold0.mean()) if len(sig) else np.nan,
                              "y1_mean_r_flat": float(res["FLAT"]["total"][m0].mean()) if len(sig) else np.nan,
                              "y1_mean_r_reenter": float(res["REENTER"]["total"][m0].mean()) if len(sig) else np.nan,
                              "y1_mean_r_reenter_skipwide": float(res["REENTER_SKIPWIDE"]["total"][m0].mean()) if len(sig) else np.nan,
                              "reentry_attempts": dg["reentry_attempts"], "reentry_skipped_beyond_stop": dg["skipped_beyond_stop"],
                              "reentry_taken": dg["taken"], "skipwide_skipped_spread_hour": dgs["skipped_spread_hour"],
                              "random_sets_short": short_sets})
            t_first = inst.t[0] if t_first is None else min(t_first, inst.t[0])
            t_last = inst.t[-1] if t_last is None else max(t_last, inst.t[-1])
        except Exception as e:      # noqa: BLE001 - recorded, step skipped for that instrument (rule 7)
            errors.append({"tf": tf, "track": tr, "group": grp, "symbol": sym, "error": "%s: %s" % (type(e).__name__, e)})
    y1o = {"r": [np.concatenate(x) if x else np.zeros(0) for x in y1["r"]],
           "t": np.concatenate(y1["t"]) if y1["t"] else np.zeros(0, np.int64),
           "dir": np.concatenate(y1["dir"]) if y1["dir"] else np.zeros(0, np.int8), "sym": y1["sym"],
           "met": np.concatenate(y1["met"]) if y1["met"] else np.zeros(0, bool)}
    return {"cell": (tf, tr, grp), "acc": acc, "y1": y1o, "inst": inst_rows, "errors": errors,
            "t_first": t_first, "t_last": t_last, "n_instr": len(rows)}


def tasks_all(tfs=("H1", "H4")):
    g = W.filtered_universe()
    out = []
    for tf in tfs:
        for tr, grp, d in C.active_groups(g, tf):
            if C.LIMIT:
                d = d.head(C.LIMIT)
            out.append((tf, tr, grp, d.to_dict("records")))
    return sorted(out, key=lambda x: -len(x[3]) * (4 if x[0] == "H1" else 1))


def summarise_cells(results):
    rows_y1, rows_rnd, rows_dist = [], [], []
    for r in results:
        tf, tr, grp = r["cell"]
        acc = r["acc"]
        st = cell_stats(acc)
        y1 = r["y1"]
        for vi, v in enumerate(VARS):
            ry = y1["r"][vi]
            row = {"tf": tf, "track": tr, "group": grp, "variant": v, "n_instruments": r["n_instr"],
                   "signals": int(st["n"][0]), "share_met_weekend": st["share_met"][0],
                   "mean_r": st["mean_r"][0, vi], "profit_factor": st["pf"][0, vi], "win_rate": st["win_rate"][0, vi],
                   "reward_risk": st["reward_risk"][0, vi], "worst_signal": st["worst"][0, vi],
                   "p01_signal": float(np.percentile(ry, 1)) if len(ry) else np.nan,
                   "p05_signal": float(np.percentile(ry, 5)) if len(ry) else np.nan,
                   "legs_per_signal": st["legs_per_signal"][0, vi],
                   "share_legs_worse_m1p2": st["share_legs_lt"][0, vi], "share_legs_stop_gapped": st["share_legs_gap"][0, vi],
                   "paired_mean_vs_hold": st["paired_mean"][0, vi], "paired_t_weekly": st["paired_t"][0, vi],
                   "n_weeks": int(st["n_weeks"][0])}
            rows_y1.append(row)
            # random sets
            ok = st["n"][1:] > 0
            mr = st["mean_r"][1:, vi][ok]
            rr = {"tf": tf, "track": tr, "group": grp, "variant": v, "n_sets": int(ok.sum()),
                  "signals_per_set_mean": float(st["n"][1:][ok].mean()) if ok.any() else np.nan,
                  "share_met_weekend": float(np.nanmean(st["share_met"][1:][ok])) if ok.any() else np.nan}
            if ok.any():
                def band(x):
                    x = x[np.isfinite(x)]
                    return (float(x.mean()), float(np.percentile(x, 5)), float(np.percentile(x, 95))) if len(x) else (np.nan,) * 3
                rr["mean_r"], rr["mean_r_p05"], rr["mean_r_p95"] = band(mr)
                rr["y1_mean_r"] = row["mean_r"]
                rr["y1_percentile_among_sets"] = float(100.0 * ((mr < row["mean_r"]).sum() + 0.5 * (mr == row["mean_r"]).sum()) / len(mr))
                rr["profit_factor"] = band(st["pf"][1:, vi][ok])[0]
                rr["win_rate"] = band(st["win_rate"][1:, vi][ok])[0]
                rr["worst_signal_mean"] = band(st["worst"][1:, vi][ok])[0]
                rr["worst_signal_min"] = float(np.min(st["worst"][1:, vi][ok]))
                rr["share_legs_worse_m1p2"] = band(st["share_legs_lt"][1:, vi][ok])[0]
                rr["share_legs_worse_m1p2_p05"], rr["share_legs_worse_m1p2_p95"] = band(st["share_legs_lt"][1:, vi][ok])[1:]
                if vi:
                    pm = st["paired_mean"][1:, vi][ok]
                    pt = st["paired_t"][1:, vi][ok]
                    rr["paired_mean_vs_hold"], rr["paired_mean_p05"], rr["paired_mean_p95"] = band(pm)
                    rr["paired_t_weekly"], rr["paired_t_p05"], rr["paired_t_p95"] = band(pt)
                    rr["y1_paired_mean_percentile_among_sets"] = float(100.0 * ((pm < row["paired_mean_vs_hold"]).sum() + 0.5 * (pm == row["paired_mean_vs_hold"]).sum()) / len(pm))
            rows_rnd.append(rr)
    return pd.DataFrame(rows_y1), pd.DataFrame(rows_rnd)


def registry_rows(y1df, run_id, data_hash, date):
    rows = []
    txt = ("Y1 55-bar break entries (close beyond previous 55-bar high/low), one position at a time, exit CH3 "
           "(stop 2A, chandelier 3A, max 256 bars) | weekend handling %s | D-031 conventions | cost model cm-mt5-0.1; "
           "commission NaN=0")
    defs = {"HOLD": "nothing special", "FLAT": "closed at the close of the last bar before a weekend break (>30h)",
            "REENTER": "FLAT then reopened at the first bar after the break, same direction, new 2A stop, remaining bars"}
    for r in y1df[y1df["variant"].isin(["HOLD", "FLAT", "REENTER"])].to_dict("records"):
        rows.append({
            "variant_id": "Y1-CH3-%s-%s-%s:%s" % (r["variant"], r["tf"], r["track"], r["group"]),
            "run_id": run_id, "date": date, "phase": "3", "family": "weekend_structure",
            "rules_hash": C.sha256_text(txt % ("%s: %s" % (r["variant"], defs[r["variant"]]))),
            "instrument_group": "%s:%s" % (r["track"], r["group"]), "timeframe": r["tf"], "direction": "both",
            "period": "discovery", "data_hash": data_hash[:16], "cost_model": "cm-mt5-0.1",
            "n_trades": int(r["signals"]), "win_rate": "%.6g" % r["win_rate"],
            "profit_factor": "%.6g" % r["profit_factor"], "reward_risk": "%.6g" % r["reward_risk"],
            "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    return rows


def write_registry(rows, path=W.REG_PATH):
    import csv
    head = list(pd.read_csv(W.MT5 / "reports" / "registry.csv", nrows=0).columns)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=head, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in head})


def run(ctx: W.WCtx, tasks=None, nproc=2, write_reg=True):
    tasks = tasks or tasks_all()
    raw = C.pool_map(cell_worker, tasks, nproc)
    res = []
    for r, tk in zip(raw, tasks):
        if isinstance(r, dict) and "error" in r:
            ctx.errors.append({"tf": tk[0], "track": tk[1], "group": tk[2], "symbol": "(cell)", "error": r["error"]})
        else:
            ctx.errors += r["errors"]
            res.append(r)
    # D-034: the 5-instrument minimum is re-checked after exclusions; cells below it are dropped and listed
    dropped = [{"tf": r["cell"][0], "track": r["cell"][1], "group": r["cell"][2], "instruments_used": len(r["inst"]),
                "instruments_listed": r["n_instr"]} for r in res if len(r["inst"]) < C.MIN_GROUP]
    res = [r for r in res if len(r["inst"]) >= C.MIN_GROUP]
    ctx.table(pd.DataFrame(dropped, columns=["tf", "track", "group", "instruments_used", "instruments_listed"]),
              "p3_cells_dropped_below_5.csv")
    res.sort(key=lambda r: (CELL_ORDER[r["cell"][0]], r["cell"][1], r["cell"][2]))
    ctx.set_range(min(r["t_first"] for r in res if r["t_first"] is not None),
                  max(r["t_last"] for r in res if r["t_last"] is not None))
    y1df, rnd = summarise_cells(res)
    ctx.table(y1df, "p3_cells_y1.csv")
    ctx.table(rnd, "p3_cells_random.csv")
    ctx.table(pd.DataFrame([x for r in res for x in r["inst"]]), "p3_instruments.csv")
    xc = [hold_crosscheck(sy, tf) for sy, tf in (("EURUSD", "H1"), ("GBPUSD", "H1"), ("USDJPY", "H1"), ("AUDUSD", "H1"),
                                                 ("XAUUSD", "H4"), ("GER40", "H1"))]
    ctx.table(pd.DataFrame(xc), "p3_hold_crosscheck.csv")
    C.write_errors(ctx)
    ctx.table(W.dropped_24_table(), "dropped_24_symbols.csv")
    if write_reg:
        rows = registry_rows(y1df, ctx.run_id, ctx.dh, pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d"))
        write_registry(rows)
        ctx.outputs.append(str(W.REG_PATH))
    figure(ctx, y1df, rnd)
    return ctx.finish({"seed": W.SEED, "n_random_sets": N_SETS, "variants": list(VARS)})


def figure(ctx, y1df, rnd):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cells = y1df[["tf", "track", "group"]].drop_duplicates().to_dict("records")
    n = len(cells)
    fig, ax = plt.subplots(figsize=(max(9, 0.95 * n), 5.6))
    cols = {"HOLD": "#4c78a8", "FLAT": "#f58518", "REENTER": "#54a24b"}
    wd = 0.27
    for ci, c in enumerate(cells):
        for vi, v in enumerate(("HOLD", "FLAT", "REENTER")):
            a = y1df[(y1df.tf == c["tf"]) & (y1df.track == c["track"]) & (y1df.group == c["group"]) & (y1df.variant == v)].iloc[0]
            b = rnd[(rnd.tf == c["tf"]) & (rnd.track == c["track"]) & (rnd.group == c["group"]) & (rnd.variant == v)].iloc[0]
            x = ci + (vi - 1) * wd
            ax.bar(x, a["mean_r"], wd * 0.92, color=cols[v], label="Y1 " + v if ci == 0 else None)
            ax.plot([x, x], [b["mean_r_p05"], b["mean_r_p95"]], color="black", lw=1.2)
            ax.plot([x - wd * 0.3, x + wd * 0.3], [b["mean_r"]] * 2, color="black", lw=1.2)
    ax.set_xticks(range(n))
    ax.set_xticklabels(["%s %s\n%s" % (c["tf"], c["track"][0].upper(), c["group"]) for c in cells], rotation=60, ha="right", fontsize=7)
    ax.axhline(0, color="#888", lw=0.7)
    ax.set_ylabel("mean R per signal (net of costs)")
    ax.set_title("A9 part 3: Y1 entries, CH3 exit, three weekend handlings\nbars = Y1; black = random entries, mean and 5th-95th percentile of 100 sets")
    ax.legend(fontsize=8)
    fig.subplots_adjust(bottom=0.32)
    ctx.figure(fig, "p3_variants_by_cell.png")
    plt.close(fig)


def main():
    ctx = W.WCtx("P3W", "research/p3_weekend/a9_part3_trades.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
