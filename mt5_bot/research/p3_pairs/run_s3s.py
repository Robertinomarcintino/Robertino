# -*- coding: utf-8 -*-
"""s3r (energy, shares) and s3s runs under the loader rules v5 (programme v1.27).

    python research/p3_pairs/run_s3s.py --mode A1|A2|B|C --groups metals,indices,all   [--out DIR --runs-root DIR (smoke)] [--no-registry]

A1  s3r part 1 descriptive for energy, shares        A2  s3r part 2 counted for energy, shares (registry_stage3r append)
B   s3s part 1 descriptive, every k x X x T x n and the reference (k 2.0, X0, T0), groups metals, indices, energy, shares
C   s3s part 2 counted, --groups from metals,indices,all (72 definitions) or energy or shares (24 each)   (registry_stage3s)"""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_portfolio_numba")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_pairs import accounts as ACC  # noqa: E402
from research.p3_pairs import pairs_def as P  # noqa: E402
from research.p3_pairs import part1 as P1  # noqa: E402
from research.p3_pairs import stretch as S  # noqa: E402
from research.p3_portfolio import account as AC  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402

LOADER = H.loader_rules_version()
assert LOADER == S.REQUIRED_LOADER, "loader rules are %r, required %r: no run may start" % (LOADER, S.REQUIRED_LOADER)
SCRIPT = "research/p3_pairs/run_s3s.py"
SUMMARY = MT5 / "reports" / "registry.csv"
KS, XS, TS = (2.5, 3.0, 3.5), ("X0", "X1"), ("T0", "T1")
MIN_COMMON = 200


def pair_groups(units):
    """usable pairs [(group, a, b)] with at least 200 common days, and the left-out list with reasons; share pairs get group 'shares'."""
    allp = list(P.PAIRS) + [("shares", a, b) for a, b in P.SHARE_PAIRS]
    usable, lefts, hist = [], [], []
    for g, a, b in allp:
        miss = [s for s in (a, b) if s not in units]
        if miss:
            lefts.append({"group": g, "pair": "%s-%s" % (a, b), "reason": "no usable D1 discovery history or conversion series for " + ",".join(miss)})
            continue
        i1, i2, days = P.common_days(units[a], units[b])
        h = {"group": g, "pair": "%s-%s" % (a, b), "track_1": None, "common_days": len(days),
             "first_common": str(pd.Timestamp(int(days[0]) * 86400, unit="s").date()) if len(days) else "", "last_common": str(pd.Timestamp(int(days[-1]) * 86400, unit="s").date()) if len(days) else ""}
        hist.append(h)
        if len(days) < MIN_COMMON:
            lefts.append({"group": g, "pair": "%s-%s" % (a, b), "reason": "%d common days (fewer than %d): no usable common discovery history" % (len(days), MIN_COMMON)})
        else:
            usable.append((g, a, b))
    return usable, lefts, hist


def pair_boundary(units, track_of, a, b):
    i1, i2, days = P.common_days(units[a], units[b])
    trk = "recent" if "recent" in (track_of[a], track_of[b]) else "long"
    bnd, share, how = H.cell_boundary(trk, [units[a].t[i1], units[b].t[i2]])
    return trk, bnd, how


def summarise(f, by):
    def agg(d):
        r = d["outcome"] == "returned"
        out = {"events": len(d), "returned_before_stop": float(r.mean()), "stopped": float((d["outcome"] == "stop").mean()), "timeout": float((d["outcome"] == "timeout").mean()),
               "median_bars": float(d["bars"].median()), "gross_pct": float(d["gross_pct"].mean()), "cost_pct": float(d["cost_pct"].mean()), "net_pct": float(d["net_pct"].mean())}
        if "entry_absz" in d:
            out["mean_entry_absz"] = float(d["entry_absz"].mean())
        return pd.Series(out)
    return f.groupby(by).apply(agg, include_groups=False).reset_index()


def start_run(mode, a):
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT, runs_root=a.runs_root)
    run["study"] = "S3s-" + mode
    run["source"] = "real"
    run["broken_bar_rule"] = "D-046"
    run["loader_rules"] = LOADER
    return run, dh


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["A1", "A2", "B", "C"])
    ap.add_argument("--groups", default="")
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    smoke = a.out is not None
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    run, dh = start_run(a.mode, a)
    date = time.strftime("%Y-%m-%d", time.gmtime())
    units, specs, conv, left, track_of, _ = S.build_units_v5()
    usable, lefts, hist = pair_groups(units)
    for h in hist:
        aa, bb = h["pair"].split("-", 1) if h["pair"].count("-") == 1 else (None, None)
    hist_df = pd.DataFrame(hist)
    outputs = []
    prefix = "%s_%s" % (a.mode.lower(), run.run_id)
    date_range = "%s .. %s (discovery periods of the tracks)" % (dl.epoch_text(min(int(u.t[0]) for u in units.values()), True), dl.epoch_text(max(int(u.t[-1]) for u in units.values()), True))
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + LOADER

    def table(df, name):
        p = tabs / ("%s_%s" % (prefix, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))
    table(hist_df, "pair_histories.csv")
    table(pd.DataFrame(lefts, columns=["group", "pair", "reason"]), "pairs_left_out.csv")
    table(pd.DataFrame(left + [{"symbol": s, "reason": "loaded outside the stage-1 cells (decision s8)"} for s in S.build_units_v5.outside]), "instrument_notes.csv")
    notes = {"loader_rules": LOADER, "date_range": date_range, "mode": a.mode}
    reg_rows, summary_n, family = [], 0, None
    if a.mode in ("A1", "B"):
        frames = []
        sel = [p for p in usable if (a.mode == "B" or p[0] in ("energy", "shares"))]
        for g, a_, b_ in sel:
            trk, bnd, how = pair_boundary(units, track_of, a_, b_)
            if a.mode == "A1":
                for n in P.NS:
                    f = P1.events_frame(units, specs, conv, (g, a_, b_), n, bnd)
                    if len(f):
                        frames.append(f.assign(boundary=bnd, k=2.0, X="X0", T="s3r", track=trk, rule="s3r"))
            else:
                for n in P.NS:
                    for (k, X, T) in [(k, X, T) for k in KS for X in XS for T in TS] + [(2.0, "X0", "T0")]:
                        f = S.events_frame2(units, specs, conv, (g, a_, b_), n, k, X, T, bnd)
                        if len(f):
                            frames.append(f.assign(boundary=bnd, track=trk, rule="s3s"))
                    f = P1.events_frame(units, specs, conv, (g, a_, b_), n, bnd)          # s3r every-crossing rule on the same data (loader v5): the effect of the loader change
                    if len(f) and g in ("metals", "indices"):
                        frames.append(f.assign(boundary=bnd, k=2.0, X="X0", T="s3r", track=trk, rule="s3r", entry_absz=np.nan))
        ev = pd.concat(frames, ignore_index=True)
        table(ev, "events.csv.gz")
        keys = ["rule", "k", "X", "T", "n"]
        table(summarise(ev.assign(group="pooled (all groups)"), keys + ["group"]), "pooled.csv")
        grp = summarise(ev, keys + ["group"])
        table(grp, "per_group.csv")
        mi = ev[ev["group"].isin(["metals", "indices"])].assign(group="metals+indices")
        table(summarise(mi, keys + ["group"]), "metals_indices.csv")
        table(summarise(ev, keys + ["group", "pair"]), "per_pair.csv")
        runlog.finish_run(run, outputs, "ok", notes={**notes, "events": int(len(ev)), "counted": False})
        print("RESULT", run.run_id, a.mode, len(ev), "events")
        return run.run_id
    # ------------------------------------------------------------------ part 2 (A2, C)
    if a.mode == "A2":
        groups = ["energy", "shares"]
        combos = [(None, None, None, n) for n in P.NS]
        family, reg_path, tagp = "s3r_named_pairs", MT5 / "reports" / "registry_stage3r.csv.gz", "PAIRS-S3R"
    else:
        groups = a.groups.split(",")
        combos = [(k, X, T, n) for k in KS for X in XS for T in TS for n in P.NS]
        family, reg_path, tagp = "s3s_extreme_stretch", MT5 / "reports" / "registry_stage3s.csv.gz", "STRETCH-S3S"
    rows, perpair, peryear, perinst, pevents, notrun = [], [], [], [], [], []
    for g in groups:
        if g == "all":
            pairs = [p for p in usable if p[0] in ("metals", "indices")]
        else:
            pairs = [p for p in usable if p[0] == g]
        for (k, X, T, n) in combos:
            did = ("S3R-n%d-%s" % (n, g)) if a.mode == "A2" else ("S3S-k%.1f-%s-%s-n%d-%s" % (k, X, T, n, g))
            if not pairs:
                notrun.append({"id": did, "reason": "no pair of the group has %d common days" % MIN_COMMON})
                continue
            Un = ACC.definition_universe(units, specs, conv, pairs, track_of, did)
            if a.mode == "A2":
                fig, res, bk, ev = ACC.run_definition(Un, pairs, n)
            else:
                fig, res, bk, ev = S.run_definition2(Un, pairs, n, k, X, T)
            rows.append({"id": did, "group": g, "k": k, "X": X, "T": T, "n": n, "pairs": ",".join("%s-%s" % (x[1], x[2]) for x in pairs), "track": Un.track, "boundary_rule": Un.boundary_rule, **fig})
            pp = ACC.per_pair(res, bk, Un)
            pp.insert(0, "id", did)
            perpair.append(pp)
            ev.insert(0, "id", did)
            pevents.append(ev)
            peryear += [{"id": did, "year": int(y), "return_pct": float(v)} for y, v in AC.per_year(res.equity, ACC.START).items()]
            pi = AC.per_instrument(res, Un.boundary)
            pi.insert(0, "id", did)
            perinst.append(pi)
            print(did, "A t=%.2f B t=%.2f weeks=%d/%d tickets=%d declined=%.2f" % (fig["A_t"], fig["B_t"], fig["A_weeks"], fig["B_weeks"], fig["tickets"], fig["declined_share"]), flush=True)
    wide = pd.DataFrame(rows)
    n_ = len(wide)
    ea, es_ = stats.chance(n_) if n_ else (0.0, 0.0)
    counts = pd.DataFrame([{"tested": n_, "not_run": len(notrun), "passed_A": int(wide["passed_A"].sum()) if n_ else 0, "survivors": int(wide["survivor"].sum()) if n_ else 0,
                            "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es_}])
    table(wide, "definitions.csv")
    table(counts, "counts.csv")
    if n_:
        table(pd.concat(perpair, ignore_index=True), "per_pair.csv")
        table(pd.concat(pevents, ignore_index=True), "pair_events.csv.gz")
        table(pd.DataFrame(peryear), "per_year.csv.gz")
        table(pd.concat(perinst, ignore_index=True), "per_instrument.csv.gz")
    table(pd.DataFrame(notrun, columns=["id", "reason"]), "not_run.csv")
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    reg = []
    for r in rows:
        txt = ("S3r named pairs (programme v1.22) group %s n %d" % (r["group"], r["n"])) if a.mode == "A2" else \
              ("S3s extreme stretch (programme v1.27) | group %s | n %d | k %.1f | %s | %s | spread ln P1 - ln P2 on common days, z from the previous n values | stop |z| >= k + 2, zero crossing, 60 bars | "
               "sizing: z decision -> k + 2 loses 0.5%% | D1 | 10,000 USD two legs equal notional" % (r["group"], r["n"], r["k"], r["X"], r["T"]))
        reg.append({"variant_id": r["id"], "run_id": run.run_id, "date": date, "phase": "3", "family": family, "rules_hash": hashlib.sha256((txt + " | " + LOADER + " | cm-mt5-0.1").encode()).hexdigest(),
                    "instrument_group": "pairs:" + r["group"], "timeframe": "D1", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1",
                    "n_trades": int(r["tickets"]), "win_rate": "", "profit_factor": "", "reward_risk": "", "max_dd_pct": f(r["max_dd"]), "ann_return_pct": f(r["ret_per_year"]),
                    "profitable_months_pct": "", "score": "", "passes_gates": str(bool(r["survivor"]))})
    reg = pd.DataFrame(reg, columns=R3.REG_COLS)
    wrote = None
    if not a.no_registry and not smoke and n_:
        wrote = reg_path
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(reg["variant_id"]), "variant ids exist already"
            reg = pd.concat([old, reg.astype(str).replace("nan", "")], ignore_index=True)
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    runlog.finish_run(run, outputs, "ok", notes={**notes, "wall_seconds": round(time.time() - t0, 1), "n_definitions": n_, "not_run": len(notrun), "n_partA_passers": int(counts["passed_A"].iloc[0]),
                                                  "n_survivors": int(counts["survivors"].iloc[0]), "registry": str(wrote) if wrote else None, "groups": groups})
    if wrote:
        cols = {"variant_id": "%s:%s" % (tagp, run.run_id), "run_id": run.run_id, "date": date, "phase": "3", "family": family,
                "rules_hash": hashlib.sha256("".join(sorted(pd.DataFrame(rows).pipe(lambda d: [x for x in reg["rules_hash"][reg["run_id"] == run.run_id]]))).encode()).hexdigest(),
                "instrument_group": "all", "timeframe": "D1", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(n_)}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        with open(SUMMARY, "ab") as fh:
            fh.write((",".join(cols.get(k, "") for k in header) + "\n").encode("utf-8"))
    print("RESULT %s %s definitions=%d not_run=%d partA_passers=%d survivors=%d" % (run.run_id, a.mode, n_, len(notrun), counts["passed_A"].iloc[0], counts["survivors"].iloc[0]))
    return run.run_id


if __name__ == "__main__":
    main()
