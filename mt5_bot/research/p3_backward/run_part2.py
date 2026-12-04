# -*- coding: utf-8 -*-
"""s3aa part 2 (programme v1.33, section 3aa; COUNTED: 32 definitions). One logged run.

    python research/p3_backward/run_part2.py [--out DIR] [--limit N] [--n-sets 500] [--no-registry]

Per cell (index cells of the harness and the commodity-and-metal cell, D1 and H1): models L and G, one per side, walk-forward in part A (B-11 / D-070), thresholds T5 / T1
from strictly earlier walk-forward predictions (B-13), the frozen models read part B once through the guard, trades through the screening kernel (B-14). 2 models x 2
thresholds x 2 sides x 4 cells = 32 definitions. Classification of a trade into part A / part B is by the time of its DECISION bar (a signal made by the walk-forward is a
part-A trade even when its entry bar is the first bar of part B). Survivor rule of s3c; random benchmark for part-A passers; financing three ways next to the kernel result."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_bwd_numba")
os.environ.setdefault("OMP_NUM_THREADS", "2")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_backward import cell as Ce  # noqa: E402
from research.p3_backward import features as Fe  # noqa: E402
from research.p3_backward import part2 as P2  # noqa: E402
from research.p3_backward import sim2  # noqa: E402
from research.p3_search import mining as M  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import core, randbench, stats  # noqa: E402

SCRIPT = "research/p3_backward/run_part2.py"
REG_COLS = R3.REG_COLS
REG_PATH = MT5 / "reports" / "registry_stage3aa.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3aa_backward"
COST_MODEL = "cm-mt5-0.1"
NOT_IN_INFO = ("USDX", "VIX")


def variant_id(kind, thr, sname, tf, track, group) -> str:
    return "BWD-%s-%s-%s-%s-%s:%s" % (kind, thr, sname.upper(), tf, track, group)


def rules_text(kind, thr, pct, sname, tf, rule, h) -> str:
    lab = "UP" if sname == "long" else "DOWN"
    mdl = ("logistic regression (L2, C 1, lbfgs, max_iter 1000) on the one-hot fifth of each of the %d features" % len(Fe.FEATURES[tf]) if kind == "L" else
           "gradient boosting (HistGradientBoostingClassifier: depth 3, 200 iterations, learning rate 0.05, min_samples_leaf 200, no early stopping, random_state 0) on the %d feature values"
           % len(Fe.FEATURES[tf]))
    return ("S3aa | %s model for the label %s (%s: entry + 3 A reached before entry - 1 A within %d bars, a bar holding both barriers is not %s, A = ATR(14) of the decision bar) | %s | "
            "walk-forward in part A (%s); fifths per instrument from bars before the fit date; labels reaching past the fit date left out | signal when the predicted probability exceeds the "
            "%dth percentile of all strictly earlier walk-forward predictions of the cell (at least 1000 needed); part B: model fitted once on all of part A, threshold = that percentile of all "
            "part-A walk-forward predictions | %s: market entry at the next open, stop 1 A, target 3 A, time exit at the close of bar %d after the decision bar, one position per instrument, "
            "D-035 spread test, hourly spread and commission of the cost model, D-046, D-034, loader rules | %s" %
            (kind, lab, lab, h, lab, mdl, rule, pct, "long" if sname == "long" else "short", h, COST_MODEL))


def cat(x):
    return pd.concat(x, ignore_index=True) if len(x) else pd.DataFrame()


def fin_rows(t, head: dict) -> list:
    """Financing three ways per part (A, B, all): kernel result, minus today's swap table, minus today's swap as a percentage of the price of the day."""
    rows = []
    for part in ("A", "B", "all"):
        m = np.ones(len(t["r"]), bool) if part == "all" else (t["part"] == part)
        r = t["r"][m]
        ft, fp = t["fin_tab"][m], t["fin_pct"][m]
        mean = lambda x: float(np.nanmean(x)) if np.isfinite(x).any() else np.nan       # noqa: E731
        rows.append({**head, "part": part, "n": int(m.sum()), "mean_r_kernel": mean(r), "mean_r_fin_table": mean(r - ft), "mean_r_fin_pct": mean(r - fp),
                     "n_fin_table_ok": int(np.isfinite(ft).sum()), "n_fin_pct_ok": int(np.isfinite(fp).sum()), "mean_fin_table_R": mean(ft), "mean_fin_pct_R": mean(fp),
                     "mean_nights": mean(t["nights"][m])})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--bench-all", action="store_true", help="smoke only: run the benchmark code path for every definition with part-A trades (tests the code, judges nothing)")
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    prog_sha = Ce.assert_programme()
    loader = Ce.assert_loader()
    out = Path(a.out or HERE)
    tabs = out / "tables" / "part2"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3aa-backward-part2"
    run["source"] = "real"
    run["loader_rules"] = loader
    run["programme_sha256"] = prog_sha
    run["instrument_lists_sha256"] = {tf: Ce.list_sha(tf) for tf in Ce.TFS}
    date = time.strftime("%Y-%m-%d", time.gmtime())
    outputs, errors = [], []
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + loader   # noqa: E731

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    res_rows, res0_rows, extra, fins, byinst, imps, wf_rows, cinfo, funnel, exu, rules, bench_in = [], [], [], [], [], [], [], [], [], [], [], []
    tmin, tmax = None, None
    for tf in Ce.TFS:
        h_bars = Fe.H_BARS[tf]
        for cd in Ce.cell_defs(tf):
            cell = Ce.prep_cell(cd, a.limit)
            errors += cell["errors"]
            if not cell["units"]:
                continue
            tc = time.time()
            units, bnd = cell["units"], cell["boundary"]
            arrs = Ce.build_arrays(cell)
            names, n_inst = arrs["names"], len(units)
            syms = [u.symbol for u in units]
            offs = arrs["feat_by_inst_offsets"]
            tt = arrs["t"]
            tmin = int(tt.min()) if tmin is None else min(tmin, int(tt.min()))
            tmax = int(tt.max()) if tmax is None else max(tmax, int(tt.max()))
            cname = "%s:%s" % (cd["track"], cd["group"])
            loc = np.concatenate([np.arange(offs[k + 1] - offs[k]) for k in range(n_inst)])
            payload = {"X": arrs["X"], "lab": arrs["lab"], "reach_t": arrs["reach_t"], "t": tt, "inst": arrs["inst"], "valid": arrs["valid"],
                       "featok": np.isfinite(arrs["X"]).all(axis=1), "loc": loc}
            Aarr, guard = Ce.split_guard(payload, tt, bnd)
            atr_by_inst = arrs["A"]
            sus = [sim2.SimUnit(u, atr_by_inst[k]) for k, u in enumerate(units)]
            del arrs, payload                          # labels of part B stay only behind the guard
            t_start = int(Aarr["t"].min())
            fdates, rule = P2.fit_dates(t_start, bnd)
            years_A = (bnd - t_start) / P2.SEC_YEAR
            base_A = {s: float((Aarr["lab"][Aarr["valid"]] == code).mean()) for s, _, code in P2.SIDES}
            pc = P2.process_cell(Aarr, guard, fdates, bnd, n_inst, names)
            B = pc["B"]
            base_B = {s: float((B["lab"][B["valid"]] == code).mean()) if B["valid"].any() else np.nan for s, _, code in P2.SIDES}
            cinfo.append({"tf": tf, "cell": cname, "n_instruments": n_inst, "boundary_date": str(pd.Timestamp(bnd, unit="s").date()), "boundary_epoch": bnd, "years_partA": years_A,
                          "walk_forward_rule": rule, "n_fits": len(fdates), "first_fit": str(pd.Timestamp(fdates[0], unit="s").date()) if fdates else "",
                          "last_fit": str(pd.Timestamp(fdates[-1], unit="s").date()) if fdates else "", "valid_rows_A": int(Aarr["valid"].sum()), "valid_rows_B": int(B["valid"].sum()),
                          "base_UP_A": base_A["long"], "base_DOWN_A": base_A["short"], "base_UP_B": base_B["long"], "base_DOWN_B": base_B["short"]})
            for (kind, sname), w in pc["wf"].items():
                lab_name = "UP" if sname == "long" else "DOWN"
                thf = pc["thr_final"][(kind, sname)]
                fl = pc["final"][(kind, sname)]
                wf_rows.append({"tf": tf, "cell": cname, "model": kind, "side": sname, "label": lab_name, "rule": rule, "n_fits": len(fdates), "n_wf_predictions": int(len(w["preds"])),
                                "n_with_T5": int(np.isfinite(w["thr"][:, 0]).sum()), "n_with_T1": int(np.isfinite(w["thr"][:, 1]).sum()),
                                "not_converged_fits": int(sum(not x["converged"] for x in w["log"])), "fits_without_model": int(sum(x["n_train"] == 0 for x in w["log"])),
                                "final_n_train": fl.n_train if fl else 0, "final_n_pos": fl.n_pos if fl else 0, "final_thr_T5": thf[0], "final_thr_T1": thf[1],
                                "n_B_predictions": int(len(pc["predB"][(kind, sname)][1])), "mean_wf_pred": float(w["preds"].mean()) if len(w["preds"]) else np.nan})
                im = pc["importance"][(kind, sname)].copy()
                im["rank"] = im["importance"].rank(ascending=False, method="first")
                imps.append(im.assign(tf=tf, cell=cname, model=kind, side=sname, importance_basis=("sum |coef| of the 5 fifths (frozen model)" if kind == "L" else
                                                                                                   "permutation, rise in log loss (frozen model, in sample)")))
            # ---- trades of the 8 definitions of the cell
            for kind in P2.MODELS:
                for sname, lname, code in P2.SIDES:
                    key = (kind, sname)
                    w = pc["wf"][key]
                    mB, pB = pc["predB"][key]
                    for ti, (thr, pct) in enumerate(P2.THRESHOLDS):
                        vid = variant_id(kind, thr, sname, tf, cd["track"], cd["group"])
                        head = {"tf": tf, "track": cd["track"], "group": cd["group"], "cell": cname, "setup": kind, "filter": thr, "exit": sname.upper(), "variant_id": vid,
                                "model": kind, "threshold": thr, "side_name": sname, "counted": True}
                        rules.append({"variant_id": vid, "rule_text": rules_text(kind, thr, pct, sname, tf, rule, h_bars)})
                        selA = np.isfinite(w["thr"][:, ti]) & (w["preds"] > w["thr"][:, ti])
                        rA = w["rows"][selA]
                        thB = pc["thr_final"][key][ti]
                        selB = np.isfinite(thB) & (pB > thB) if len(pB) else np.zeros(0, bool)
                        parts = (("A", Aarr, rA), ("B", B, mB[selB] if len(mB) else np.zeros(0, np.int64)))
                        res_p = {"net": [], "zero": []}
                        n_sig, hit_sig = {"A": len(rA), "B": int(selB.sum())}, {}
                        status = {}
                        for pn, src, rr in parts:
                            hit_sig[pn] = float((src["lab"][rr] == code).mean()) if len(rr) else np.nan
                            for ii in range(n_inst):
                                mi = src["inst"][rr] == ii
                                if not mi.any():
                                    continue
                                lc = src["loc"][rr][mi]
                                hit = (src["lab"][rr][mi] == code)
                                o_ = np.argsort(lc, kind="stable")
                                lc, hit = lc[o_], hit[o_]
                                for pas in ("net", "zero"):
                                    r_ = sim2.run_unit(sus[ii], lc, 1 if sname == "long" else -1, h_bars, zero_cost=(pas == "zero"))
                                    if len(r_["r"]):
                                        r_["hit"] = hit[np.searchsorted(lc, r_["loc"])]
                                    res_p[pas].append((pn, ii, r_))
                                    if pas == "net":
                                        status[(pn, ii)] = r_["status"]

                        def arrays(lst):
                            d = {k: [] for k in ("t_entry", "t_exit", "r", "side", "inst", "stop_a", "floor", "part", "fin_tab", "fin_pct", "nights", "hit", "reason", "loc")}
                            for pn, ii, r_ in lst:
                                nn = len(r_["r"])
                                if not nn:
                                    continue
                                su = sus[ii]
                                d["t_entry"].append(su.t[r_["loc"]])                    # time of the decision bar
                                d["t_exit"].append(su.t[r_["i_exit"]])
                                d["r"].append(r_["r"])
                                d["side"].append(np.full(nn, 1 if sname == "long" else -1, np.int8))
                                d["inst"].append(np.full(nn, ii, np.int32))
                                d["stop_a"].append(np.ones(nn))
                                d["floor"].append(np.zeros(nn, bool))
                                d["part"].append(np.full(nn, pn))
                                d["fin_tab"].append(r_["fin_tab"])
                                d["fin_pct"].append(r_["fin_pct"])
                                d["nights"].append(r_["nights"])
                                d["hit"].append(r_["hit"])
                                d["reason"].append(r_["reason"])
                                d["loc"].append(r_["loc"])
                            return {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in d.items()}
                        tn, tz = arrays(res_p["net"]), arrays(res_p["zero"])
                        for lab_, tr_, dst in (("net", tn, res_rows), ("zero", tz, res0_rows)):
                            for r_ in stats.definition_rows(tr_, bnd):
                                dst.append({**head, **r_})
                        mA_, mB_ = tn["part"] == "A", tn["part"] == "B"
                        rr_ = tn["r"]
                        st_tot = {pn: sum((v for (p_, _), v in status.items() if p_ == pn), np.zeros(len(core.STATUS_NAMES) + 1, np.int64)) for pn in ("A", "B")}
                        extra.append({**head, "n_wf_predictions": int(len(w["preds"])), "n_B_predictions": int(len(pB)), "n_signals_A": n_sig["A"], "n_signals_B": n_sig["B"],
                                      "n_trades_A": int(mA_.sum()), "n_trades_B": int(mB_.sum()), "hit_signals_A": hit_sig["A"], "hit_signals_B": hit_sig["B"],
                                      "hit_traded_A": float(tn["hit"][mA_].mean()) if mA_.any() else np.nan, "hit_traded_B": float(tn["hit"][mB_].mean()) if mB_.any() else np.nan,
                                      "base_rate_A": base_A[sname], "base_rate_B": base_B[sname], "thr_final": thB, "win_rate_pooled": float((rr_ > 0).mean()) if len(rr_) else np.nan,
                                      "n_trades_all": int(len(rr_)), "profit_factor": stats_pf(rr_), "reward_risk": stats.reward_risk(rr_) if len(rr_) else np.nan,
                                      "share_target": float((tn["reason"] == 3).mean()) if len(rr_) else np.nan, "share_stopped": float(np.isin(tn["reason"], (1, 2)).mean()) if len(rr_) else np.nan,
                                      "share_time": float((tn["reason"] == 4).mean()) if len(rr_) else np.nan, **{"status_%s_%s" % (pn, nm): int(st_tot[pn][q]) for pn in ("A", "B")
                                                                                                                    for q, nm in enumerate(core.STATUS_NAMES)}})
                        fins += fin_rows(tn, head)
                        # per instrument
                        for pn in ("A", "B"):
                            for ii in range(n_inst):
                                m = (tn["part"] == pn) & (tn["inst"] == ii)
                                if m.any():
                                    byinst.append({**head, "part": pn, "symbol": syms[ii], "n": int(m.sum()), "mean_r": float(tn["r"][m].mean()), "hit_rate": float(tn["hit"][m].mean())})
                        # information only: index cell without USDX and VIX
                        if cd["group"] == "index":
                            keep = np.array([s_ not in NOT_IN_INFO for s_ in syms])[tn["inst"].astype(int)] if len(tn["inst"]) else np.zeros(0, bool)
                            for pn in ("A", "B"):
                                m = keep & (tn["part"] == pn)
                                b = stats.block(tn["r"][m], tn["t_entry"][m], tn["inst"][m], tn["stop_a"][m], tn["floor"][m])
                                exu.append({**head, "part": pn, "n": b["n"], "mean_r": b["mean_r"], "t_weekly": b["t_weekly"], "share_inst_pos": b["share_inst_pos"],
                                            "n_with_usdx_vix": int(((tn["part"] == pn)).sum())})
                        bench_in.append({"vid": vid, "tf": tf, "cname": cname, "track": cd["track"], "group": cd["group"], "h": h_bars, "boundary": bnd, "tn": tn,
                                         "ncell": len(cinfo) - 1, "side": sname})
            # keep what the benchmark needs for this cell, drop the rest
            cell_units = [{"t": su.t, "o": su.o, "h": su.h, "l": su.l, "c": su.c, "A": su.A, "sp": su.sp, "ok": su.ok, "swh": su.swh, "swl": su.swl, "comm": su.comm} for su in sus]
            for bi in bench_in:
                if bi["cname"] == cname and bi["tf"] == tf and "units" not in bi:
                    bi["units"] = cell_units
            del pc, Aarr, B, guard
            print("cell %s %s done: %d fits, rule %s, %.0fs" % (tf, cname, len(fdates), rule[:20], time.time() - tc), flush=True)
    date_range = ("%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; D-046)" % (dl.epoch_text(tmin, True), dl.epoch_text(tmax, True))) if tmin else "no data"
    results = pd.DataFrame(res_rows)
    results0 = pd.DataFrame(res0_rows)
    wide = stats.wide_table(results)
    wide0 = stats.wide_table(results0)
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all"]].rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    wide = wide.merge(zc, on="variant_id", how="left")
    ex = pd.DataFrame(extra)
    wide = wide.merge(ex.drop(columns=["tf", "track", "group", "cell", "setup", "filter", "exit", "counted"]), on="variant_id", how="left")
    counts = stats.counts_table(wide)
    print("stats done: %d definitions x cells" % len(wide), flush=True)
    # ---- random benchmark of part-A passers
    brows = []
    passers = wide[wide["pass_A"]]
    if a.bench_all:
        assert smoke, "--bench-all is for smoke runs only"
        passers = wide[wide["n_A"].fillna(0) > 0]
    for r in passers.itertuples(index=False):
        bi = next(b for b in bench_in if b["vid"] == r.variant_id)
        tn = bi["tn"]
        real = []
        for ii in range(len(bi["units"])):
            m = tn["inst"] == ii
            lA, lB = (m & (tn["part"] == "A")), (m & (tn["part"] == "B"))
            nl = (lambda mm: int(((tn["side"] > 0) & mm).sum()))
            ns = (lambda mm: int(((tn["side"] < 0) & mm).sum()))
            real.append({"nlA": nl(lA), "nsA": ns(lA), "nlB": nl(lB), "nsB": ns(lB)})
        spec = core.ExitSpec("BWD", target_r=sim2.TARGET_R, max_bars=bi["h"])
        rb = randbench.run_benchmark(bi["units"], real, np.array([1.0]), np.array([np.nan]), bi["boundary"], spec, a.n_sets, (bi["ncell"], 0))
        row = randbench.percentile_row({"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}, rb)
        row["variant_id"] = r.variant_id
        row["seed"] = int(randbench.SEED)
        brows.append(row)
    bench = pd.DataFrame(brows)
    surv = wide[wide["survivor"]]
    if len(surv) and len(bench):
        surv = surv.merge(bench, on="variant_id", how="left")
    print("benchmark done: %d part-A passers, %d survivors" % (len(passers), len(surv)), flush=True)
    keep_cols = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B",
                 "mean_r_A_zero", "mean_r_B_zero", "pass_B", "survivor"]
    pb = passers[keep_cols].merge(bench, on="variant_id", how="left") if len(bench) else passers[keep_cols].copy()
    table(results, "p2_results_long.csv.gz")
    table(results0, "p2_results_zero_cost_long.csv.gz")
    table(wide, "p2_definitions.csv.gz")
    table(counts, "p2_counts.csv")
    table(surv, "p2_survivors.csv")
    table(pb, "p2_partA_passers_benchmark.csv")
    table(pd.DataFrame(fins), "p2_financing.csv")
    table(pd.DataFrame(byinst), "p2_by_instrument.csv.gz")
    table(cat(imps), "p2_features_used.csv")
    table(pd.DataFrame(wf_rows), "p2_walkforward.csv")
    table(pd.DataFrame(cinfo), "p2_cells.csv")
    table(pd.DataFrame(exu), "p2_index_ex_usdx_vix_info_only.csv")
    table(pd.DataFrame(rules), "p2_rules_text.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "p2_skipped_units.csv")
    # ---- registry
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    rt = {r["variant_id"]: r["rule_text"] for r in rules}
    reg = []
    for r in wide.itertuples(index=False):
        reg.append({"variant_id": r.variant_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": hashlib.sha256(rt[r.variant_id].encode()).hexdigest(),
                    "instrument_group": r.cell, "timeframe": r.tf, "direction": r.side_name, "period": "discovery", "data_hash": dh[:16], "cost_model": COST_MODEL,
                    "n_trades": int(r.n_trades_all), "win_rate": f(r.win_rate_pooled), "profit_factor": f(r.profit_factor), "reward_risk": f(r.reward_risk), "max_dd_pct": "", "ann_return_pct": "",
                    "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(wide) and reg["variant_id"].str.startswith("BWD-").all()
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3aa.csv.gz"
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(reg["variant_id"])
            reg_w = pd.concat([old, reg.astype(str).replace("nan", "")], ignore_index=True)
        else:
            reg_w = reg
        reg_w.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "loader_rules": loader, "programme_sha256": prog_sha, "instrument_lists_sha256": run["instrument_lists_sha256"],
             "n_definitions_x_cells_counted": int(len(wide)), "n_partA_passers": int(len(passers)), "n_survivors": int(len(surv)), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED,
             "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None, "counted": True}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        cols = {"variant_id": "BWD-S3AA:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": rules_hash, "instrument_group": "all",
                "timeframe": "D1/H1", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": COST_MODEL, "n_trades": str(int(len(wide)))}
        line = ",".join(cols.get(k, "") for k in header)
        assert len(line.split(",")) == 21 == len(header), "summary row has %d fields" % len(line.split(","))
        with open(SUMMARY, "ab") as fh:
            fh.write((line + "\n").encode("utf-8"))
    print("RESULT %s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, len(wide), len(passers), len(surv), wall))
    return run.run_id


def stats_pf(r):
    r = np.asarray(r, float)
    w, l = r[r > 0].sum(), -r[r < 0].sum()
    return float(w / l) if l > 0 else np.nan


if __name__ == "__main__":
    main()
