# -*- coding: utf-8 -*-
"""s3am part 3 repeated on the ZERO-COST trades of P3-0144 (descriptive, NOT counted, no registry row). Same units, dates, windows and thresholds; choice made on zero-cost trades.
Every table is marked: zero cost, descriptive, not a tradable result."""
import os, sys, time
from pathlib import Path
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_openclose_numba")
import numpy as np
import pandas as pd
from scipy import stats as sst
HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl
from research.common import runlog
from research.p3_atlas import common as C
from research.p3_openclose import common_am as CA, oc
from research.p3_search import harness as H, mining as M
from research.p3_sessions import libses as LS
from research.p3_setups import run_stage3 as R3

SRC = MT5 / "runs" / "P3-0144" / "raw"
MARK = "ZERO COST, DESCRIPTIVE, NOT A TRADABLE RESULT (choice and following period both on zero-cost trades unless a column says real cost); not counted; source run P3-0144"


def main():
    assert H.loader_rules_version() == CA.LOADER_RULES
    hashes = CA.assert_frozen()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script="research/p3_openclose/run_part3_zero.py", args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT)
    run["study"] = "S3am-part3-zero-descriptive"; run["counted"] = False; run["source_run"] = "P3-0144"
    run["loader_rules_v5"] = CA.LOADER_RULES; run.update(hashes)
    dates_rows, pooled_rows, corr_rows = [], [], []
    for c in CA.build_cells():
        d = LS.cell_dir(SRC, c["tf"], c["track"], c["group"])
        names = sorted(p.name[:-9] for p in d.glob("*.unit.npz"))
        symbols = [n.split("_", 1)[1] for n in names]
        tf_, tl_ = {}, {}
        for n, s in zip(names, symbols):
            with np.load(d / (n + ".unit.npz")) as z:
                tf_[s], tl_[s] = int(z["t"][0]), int(z["t"][-1])
        tn = LS.CellRaw(str(SRC), c["tf"], c["track"], c["group"], names, "net").trades_all()
        tz = LS.CellRaw(str(SRC), c["tf"], c["track"], c["group"], names, "zero").trades_all()
        nd = int(tz["d"].max()) + 1
        units = {}
        for dd in range(nd):
            for i in range(len(names)):
                m = (tz["d"] == dd) & (tz["inst"] == i)
                mn = (tn["d"] == dd) & (tn["inst"] == i)
                units[(dd, i)] = {"t_entry": tz["t_entry"][m], "t_exit": tz["t_exit"][m], "r": tz["r"][m], "t_first": tf_[symbols[i]],
                                  "ne": tn["t_entry"][mn], "nr": tn["r"][mn]}
        Ts = oc.half_year_starts(min(tf_.values()), max(tl_.values()))
        cell = "%s:%s" % (c["track"], c["group"])
        for win in ("W12", "W6"):
            acc = {"RECENT": [], "REST": []}          # (week, r) lists
            allr = {"RECENT": [], "REST": [], "RECENT_real": []}
            cors = []
            for T in Ts:
                T2 = oc.add_months(T, 6)
                ch = oc.choose(units, T, win)
                if not ch:
                    continue
                exp, nel, nch = 0.0, 0, 0
                pos = {"RECENT": [], "REST": []}
                agg = {"RECENT": [0, 0.0], "REST": [0, 0.0]}
                real_n, real_s = 0, 0.0
                wm, fm = [], []
                for key, (chosen, elig, n, mean, tt) in ch.items():
                    u = units[key]
                    if elig:
                        nel += 1
                        exp += float(sst.t.sf(oc.T_MIN, n - 1))
                    nch += int(chosen)
                    kind = "RECENT" if chosen else "REST"
                    m = (u["t_entry"] >= T) & (u["t_entry"] < T2)
                    x = u["r"][m]
                    if len(x):
                        pos[kind].append(float(x.mean())); agg[kind][0] += len(x); agg[kind][1] += float(x.sum())
                        allr[kind].append(np.c_[M.week_index(u["t_entry"][m]), x])
                        if elig:
                            wm.append(mean); fm.append(float(x.mean()))
                    if chosen:
                        mr = (u["ne"] >= T) & (u["ne"] < T2)
                        real_n += int(mr.sum()); real_s += float(u["nr"][mr].sum())
                        if mr.any():
                            allr["RECENT_real"].append(u["nr"][mr])
                rho = float(sst.spearmanr(wm, fm)[0]) if len(wm) >= 5 else np.nan
                if np.isfinite(rho):
                    cors.append(rho)
                dates_rows.append({"cell": cell, "window": win, "date": str(pd.Timestamp(T, unit="s").date()), "units_with_history": len(ch), "units_eligible": nel, "units_chosen": nch,
                                   "units_expected_by_chance": exp, "chosen_with_following_trades": len(pos["RECENT"]), "share_chosen_positive_following_zero_cost": float(np.mean(np.asarray(pos["RECENT"]) > 0)) if pos["RECENT"] else np.nan,
                                   "notchosen_with_following_trades": len(pos["REST"]), "share_notchosen_positive_following_zero_cost": float(np.mean(np.asarray(pos["REST"]) > 0)) if pos["REST"] else np.nan,
                                   "n_trades_chosen": agg["RECENT"][0], "mean_r_chosen_zero_cost": agg["RECENT"][1] / agg["RECENT"][0] if agg["RECENT"][0] else np.nan,
                                   "n_trades_notchosen": agg["REST"][0], "mean_r_notchosen_zero_cost": agg["REST"][1] / agg["REST"][0] if agg["REST"][0] else np.nan,
                                   "mean_r_chosen_real_cost": real_s / real_n if real_n else np.nan, "n_trades_chosen_real_cost": real_n, "rank_corr_window_vs_following_zero_cost": rho, "n_units_in_rank_corr": len(wm)})
            # pooled
            def arr(k): return np.vstack(allr[k]) if allr[k] else np.zeros((0, 2))
            a, b = arr("RECENT"), arr("REST")
            def wk(x):
                if not len(x): return pd.Series(dtype=float)
                return pd.DataFrame({"w": x[:, 0], "r": x[:, 1]}).groupby("w")["r"].mean()
            wa, wb = wk(a), wk(b)
            j = wa.index.intersection(wb.index)
            dif = (wa[j] - wb[j]).to_numpy()
            tdiff = float(dif.mean() / (dif.std(ddof=1) / np.sqrt(len(dif)))) if len(dif) > 5 and dif.std(ddof=1) > 0 else np.nan
            rr = np.concatenate(allr["RECENT_real"]) if allr["RECENT_real"] else np.zeros(0)
            dd_ = pd.DataFrame([r for r in dates_rows if r["cell"] == cell and r["window"] == win])
            pooled_rows.append({"cell": cell, "window": win, "dates": len(dd_), "units_eligible_total": int(dd_["units_eligible"].sum()), "units_chosen_total": int(dd_["units_chosen"].sum()),
                                "units_expected_by_chance_total": float(dd_["units_expected_by_chance"].sum()), "n_trades_chosen": len(a), "mean_r_chosen_zero_cost": float(a[:, 1].mean()) if len(a) else np.nan,
                                "n_trades_notchosen": len(b), "mean_r_notchosen_zero_cost": float(b[:, 1].mean()) if len(b) else np.nan, "weeks_with_both": len(j),
                                "weekly_t_of_difference_chosen_minus_notchosen": tdiff, "n_trades_chosen_real_cost": len(rr), "mean_r_chosen_real_cost": float(rr.mean()) if len(rr) else np.nan,
                                "share_chosen_positive_following_zero_cost_pooled_over_dates": float(np.nanmean(dd_["share_chosen_positive_following_zero_cost"])) if dd_["share_chosen_positive_following_zero_cost"].notna().any() else np.nan,
                                "share_notchosen_positive_following_zero_cost_pooled_over_dates": float(np.nanmean(dd_["share_notchosen_positive_following_zero_cost"])),
                                "mean_rank_corr_over_dates": float(np.mean(cors)) if cors else np.nan, "dates_in_rank_corr": len(cors)})
    tabs = HERE / "tables"
    footer = runlog.figure_footer(run.run_id, dh, "discovery, see source run P3-0144") + " | " + H.loader_rules_version() + " | cost model cm-mt5-0.1 | " + MARK
    outs = []
    for df, nm in ((pd.DataFrame(dates_rows), "part3_zero_cost_by_date.csv"), (pd.DataFrame(pooled_rows), "part3_zero_cost_pooled.csv")):
        p = tabs / ("am3z_%s_%s" % (run.run_id, nm)); R3.write_table(df, p, footer); outs.append(str(p))
    runlog.finish_run(run, outs, "ok", notes={"descriptive": True, "counted": False, "marker": MARK, **hashes})
    print("RESULT", run.run_id)


main()
