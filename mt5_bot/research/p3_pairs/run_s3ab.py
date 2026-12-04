# -*- coding: utf-8 -*-
"""s3ab: the pair tests of s3r and s3s rerun with financing as a percentage of price (programme v1.33, issue I-027).

    python research/p3_pairs/run_s3ab.py --mode events|counted [--out DIR --runs-root DIR (smoke)] [--no-registry] [--limit N]

events   descriptive part 1 (part A only, NOT counted): the s3s events of every k x X x T x n with gross, spread, commission and financing under the three treatments (percent, table, none).
counted  the 130 definitions of s3r (10) and s3s (120), each run once under the percentage treatment (JUDGED, by the rule of its section: parts A and B on weekly account returns, s3o rule) and, beside it and
         NOT judged, under today's table and under no financing. The table run must reproduce the earlier logged numbers; the comparison is written (fp_repro_check). Registry
         reports/registry_stage3ab.csv.gz (variant_id = old id + '-FP') and a summary row in reports/registry.csv.
Nothing of the old pair code is changed (financing_pct.py wraps the instruments)."""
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
from research.p3_pairs import financing_pct as FP  # noqa: E402
from research.p3_pairs import pairs_def as P  # noqa: E402
from research.p3_pairs import run_s3s as RS  # noqa: E402
from research.p3_pairs import stretch as S  # noqa: E402
from research.p3_portfolio import account as AC  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402

SCRIPT = "research/p3_pairs/run_s3ab.py"
PROGRAMME = MT5 / "library" / "00_phase3_programme.md"
REG_PATH = MT5 / "reports" / "registry_stage3ab.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3ab_pairs_fin_pct"
TABLES = HERE / "tables"
OLD_DEF = {"S3R-old": "part2_P3-0095_definitions.csv", "S3R-v5": "a2_P3-0102_definitions.csv", "S3S-72": "c_P3-0104_definitions.csv", "S3S-energy": "c_P3-0105_definitions.csv",
           "S3S-shares": "c_P3-0106_definitions.csv"}
COMPARE_COLS = ["mean_w", "t_w", "A_mean", "A_t", "B_mean", "B_t", "ret_per_year", "max_dd", "net_usd", "gross_usd", "spread_usd", "commission_usd", "financing_usd", "tickets"]
FIN_TEXT = "financing = today's swap as a percentage of the reference price (night fraction of the holding-cost sheet), applied to the price of the day, weekday multipliers as they are (s3ab)"


def assert_programme():
    sha = hashlib.sha256(PROGRAMME.read_bytes()).hexdigest()
    assert sha == FP.PROGRAMME_SHA, "programme file hash %s, expected %s" % (sha, FP.PROGRAMME_SHA)
    return sha


def start_run(study, a):
    dh = dl.data_hash(C.REPO, C.EXPORT)
    sha = assert_programme()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT, runs_root=a.runs_root)
    run["study"] = study
    run["source"] = "real"
    run["broken_bar_rule"] = "D-046"
    run["loader_rules"] = RS.LOADER
    run["programme_sha256"] = sha
    run["financing_treatment"] = FIN_TEXT
    return run, dh


# ------------------------------------------------------------------------------------------------ definitions
def build_definitions(limit=None):
    """[{id, src, group, n, k, X, T, Un, pairs, kind}] of the 130 definitions in the order of the old runs, and the universes' time range."""
    out, notrun = [], []
    # --- s3r groups metals, indices, all: P3-0095 path (the module's own units with D-051), as run_part2.py
    units, specs, conv, left, track_of, d051 = P.build_units()
    ok, _ = P.usable_pairs(units)
    usable = []
    for g, a_, b_ in ok:
        if len(P.common_days(units[a_], units[b_])[2]) >= 200:
            usable.append((g, a_, b_))
    t_rng = [min(int(units[s].t[0]) for s in units), max(int(units[s].t[-1]) for s in units)]
    for g in P.GROUPS:
        pairs = [p for p in usable if g == "all" or p[0] == g]
        for n in P.NS:
            did = "S3R-n%d-%s" % (n, g)
            if not pairs:
                notrun.append({"id": did, "reason": "no pair of the group has a common D1 discovery history (as P3-0095)"})
                continue
            out.append({"id": did, "src": "S3R-old", "group": g, "n": n, "k": np.nan, "X": "", "T": "", "Un": ACC.definition_universe(units, specs, conv, pairs, track_of, did), "pairs": pairs, "kind": "s3r"})
    # --- s3r energy, shares and every s3s definition: loader-v5 path (run_s3s.py)
    units5, specs5, conv5, left5, track5, _ = S.build_units_v5()
    usable5, lefts5, hist5 = RS.pair_groups(units5)
    t_rng = [min(t_rng[0], min(int(u.t[0]) for u in units5.values())), max(t_rng[1], max(int(u.t[-1]) for u in units5.values()))]
    for g in ("energy", "shares"):
        pairs = [p for p in usable5 if p[0] == g]
        for n in P.NS:
            did = "S3R-n%d-%s" % (n, g)
            if not pairs:
                notrun.append({"id": did, "reason": "no pair of the group has %d common days" % RS.MIN_COMMON})
                continue
            out.append({"id": did, "src": "S3R-v5", "group": g, "n": n, "k": np.nan, "X": "", "T": "", "Un": ACC.definition_universe(units5, specs5, conv5, pairs, track5, did), "pairs": pairs, "kind": "s3r"})
    for src, groups in (("S3S-72", ["metals", "indices", "all"]), ("S3S-energy", ["energy"]), ("S3S-shares", ["shares"])):
        for g in groups:
            pairs = [p for p in usable5 if p[0] in ("metals", "indices")] if g == "all" else [p for p in usable5 if p[0] == g]
            for k in RS.KS:
                for X in RS.XS:
                    for T in RS.TS:
                        for n in P.NS:
                            did = "S3S-k%.1f-%s-%s-n%d-%s" % (k, X, T, n, g)
                            if not pairs:
                                notrun.append({"id": did, "reason": "no pair of the group has %d common days" % RS.MIN_COMMON})
                                continue
                            out.append({"id": did, "src": src, "group": g, "n": n, "k": k, "X": X, "T": T, "Un": ACC.definition_universe(units5, specs5, conv5, pairs, track5, did),
                                        "pairs": pairs, "kind": "s3s"})
    if limit:
        out = out[:limit]
    return out, notrun, t_rng, {"left": left + left5, "lefts5": lefts5, "hist5": hist5, "d051": d051}


def run_one(d, tr):
    with FP.treatment(tr):
        if d["kind"] == "s3r":
            return ACC.run_definition(d["Un"], d["pairs"], d["n"])
        return S.run_definition2(d["Un"], d["pairs"], d["n"], d["k"], d["X"], d["T"])


def rules_text(d):
    if d["kind"] == "s3r":
        base = "S3r named pairs (programme v1.22) group %s n %d" % (d["group"], d["n"])
    else:
        base = ("S3s extreme stretch (programme v1.27) | group %s | n %d | k %.1f | %s | %s | spread ln P1 - ln P2 on common days, z from the previous n values | stop |z| >= k + 2, zero crossing, "
                "60 bars | sizing: z decision -> k + 2 loses 0.5%% | D1 | 10,000 USD two legs equal notional" % (d["group"], d["n"], d["k"], d["X"], d["T"]))
    return base + " | " + FIN_TEXT + " | programme v1.33 | " + RS.LOADER + " | cm-mt5-0.1"


def make_writer(run, dh, date_range, prefix, outputs, tabs):
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + RS.LOADER + " | financing: " + FIN_TEXT[:60] + "..."

    def table(df, name):
        p = tabs / ("%s_%s_%s" % (prefix, run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))
    return table


# ------------------------------------------------------------------------------------------------ counted
def main_counted(a):
    smoke = a.out is not None
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    run, dh = start_run("S3ab-counted", a)
    date = time.strftime("%Y-%m-%d", time.gmtime())
    defs, notrun, t_rng, meta = build_definitions(a.limit)
    date_range = "%s .. %s (discovery periods of the tracks)" % (dl.epoch_text(t_rng[0], True), dl.epoch_text(t_rng[1], True))
    outputs = []
    table = make_writer(run, dh, date_range, "fp", outputs, tabs)
    rows = {t: [] for t in FP.TREATMENTS}
    perpair, peryear, perinst, pevents = [], [], [], []
    for d in defs:
        for tr in FP.TREATMENTS:
            fig, res, bk, ev = run_one(d, tr)
            rows[tr].append({"id": d["id"], "src": d["src"], "group": d["group"], "k": d["k"], "X": d["X"], "T": d["T"], "n": d["n"], "pairs": ",".join("%s-%s" % (x[1], x[2]) for x in d["pairs"]),
                             "track": d["Un"].track, "boundary_rule": d["Un"].boundary_rule, "financing": tr, **fig})
            if tr == "pct":
                pp = ACC.per_pair(res, bk, d["Un"])
                pp.insert(0, "id", d["id"])
                perpair.append(pp)
                ev.insert(0, "id", d["id"])
                pevents.append(ev)
                peryear += [{"id": d["id"], "year": int(y), "return_pct": float(v)} for y, v in AC.per_year(res.equity, ACC.START).items()]
                pi = AC.per_instrument(res, d["Un"].boundary)
                pi.insert(0, "id", d["id"])
                perinst.append(pi)
        r = rows["pct"][-1]
        q = {t: rows[t][-1] for t in FP.TREATMENTS}
        print(d["id"], "pct A t=%.2f B t=%.2f | table A t=%.2f | none A t=%.2f | tickets %d declined %.2f" % (r["A_t"], r["B_t"], q["table"]["A_t"], q["none"]["A_t"], r["tickets"], r["declined_share"]), flush=True)
    wide = {t: pd.DataFrame(rows[t]) for t in FP.TREATMENTS}
    n_ = len(defs)
    ea, es_ = stats.chance(n_) if n_ else (0.0, 0.0)
    cnt = [{"treatment": t, "judged": t == "pct", "tested": n_, "not_run": len(notrun), "passed_A": int(wide[t]["passed_A"].sum()), "survivors": int(wide[t]["survivor"].sum()),
            "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es_} for t in FP.TREATMENTS]
    counts = pd.DataFrame(cnt)
    for t in FP.TREATMENTS:
        table(wide[t], "definitions_%s.csv" % t)
    table(counts, "counts.csv")
    # side-by-side
    key = ["id", "src", "group", "k", "X", "T", "n"]
    cmp_ = wide["pct"][key].copy()
    for t in FP.TREATMENTS:
        w = wide[t]
        for c in COMPARE_COLS + ["passed_A", "survivor"]:
            cmp_["%s_%s" % (c, t)] = w[c].to_numpy()
    table(cmp_, "compare.csv")
    # cost split by group and treatment (USD on the 10,000 account, summed over definitions) and per ticket
    split = []
    for t in FP.TREATMENTS:
        w = wide[t]
        for g, x in list(w.groupby("src")) + [("all", w)]:
            split.append({"financing": t, "set": g, "definitions": len(x), "tickets": int(x["tickets"].sum()), "gross_usd": x["gross_usd"].sum(), "spread_usd": x["spread_usd"].sum(),
                          "commission_usd": x["commission_usd"].sum(), "financing_usd": x["financing_usd"].sum(), "net_usd": x["net_usd"].sum()})
    table(pd.DataFrame(split), "cost_split.csv")
    # reproduction check of the table treatment against the earlier logged tables
    chk = []
    for src, fn in OLD_DEF.items():
        p = TABLES / fn
        if not p.exists():
            continue
        old = pd.read_csv(p, comment="#").set_index("id")
        new = wide["table"].set_index("id")
        ids = [i for i in old.index if i in new.index]
        if not ids:
            continue
        for c in COMPARE_COLS + ["passed_A", "survivor", "A_weeks", "B_weeks", "declined_share"]:
            if c in old.columns and c in new.columns:
                dv = (new.loc[ids, c].astype(float) - old.loc[ids, c].astype(float)).abs()
                chk.append({"old_table": fn, "column": c, "definitions": len(ids), "max_abs_diff": float(dv.max())})
    table(pd.DataFrame(chk), "repro_check.csv")
    table(pd.concat(perpair, ignore_index=True), "per_pair.csv")
    table(pd.concat(pevents, ignore_index=True), "pair_events.csv.gz")
    table(pd.DataFrame(peryear), "per_year.csv.gz")
    table(pd.concat(perinst, ignore_index=True), "per_instrument.csv.gz")
    table(pd.DataFrame(notrun, columns=["id", "reason"]), "not_run.csv")
    table(pd.DataFrame(meta["lefts5"], columns=["group", "pair", "reason"]), "pairs_left_out.csv")
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    reg = []
    for d, r in zip(defs, rows["pct"]):
        reg.append({"variant_id": d["id"] + "-FP", "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": hashlib.sha256(rules_text(d).encode()).hexdigest(),
                    "instrument_group": "pairs:" + d["group"], "timeframe": "D1", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1",
                    "n_trades": int(r["tickets"]), "win_rate": "", "profit_factor": "", "reward_risk": "", "max_dd_pct": f(r["max_dd"]), "ann_return_pct": f(r["ret_per_year"]),
                    "profitable_months_pct": "", "score": "", "passes_gates": str(bool(r["survivor"]))})
    reg = pd.DataFrame(reg, columns=R3.REG_COLS)
    wrote = None
    if not a.no_registry and not smoke:
        wrote = REG_PATH
        assert not REG_PATH.exists(), "registry_stage3ab.csv.gz exists already"
        reg.to_csv(REG_PATH, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(REG_PATH))
    pc = counts[counts["judged"]].iloc[0]
    runlog.finish_run(run, outputs, "ok", notes={"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "n_definitions": n_, "not_run": len(notrun), "n_partA_passers": int(pc["passed_A"]),
                                                  "n_survivors": int(pc["survivors"]), "registry": str(wrote) if wrote else None, "loader_rules": RS.LOADER, "financing": FIN_TEXT})
    if wrote:
        cols = {"variant_id": "PAIRS-S3AB:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                "rules_hash": hashlib.sha256("".join(sorted(reg["rules_hash"])).encode()).hexdigest(), "instrument_group": "all", "timeframe": "D1", "direction": "both", "period": "discovery",
                "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(n_)}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        with open(SUMMARY, "ab") as fh:
            fh.write((",".join(cols.get(k, "") for k in header) + "\n").encode("utf-8"))
    print("RESULT %s counted definitions=%d not_run=%d partA_passers=%d survivors=%d" % (run.run_id, n_, len(notrun), pc["passed_A"], pc["survivors"]))
    return run.run_id


# ------------------------------------------------------------------------------------------------ events
def main_events(a):
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    run, dh = start_run("S3ab-events", a)
    units, specs, conv, left, track_of, _ = S.build_units_v5()
    usable, lefts, hist = RS.pair_groups(units)
    date_range = "%s .. %s (discovery periods of the tracks)" % (dl.epoch_text(min(int(u.t[0]) for u in units.values()), True), dl.epoch_text(max(int(u.t[-1]) for u in units.values()), True))
    outputs = []
    table = make_writer(run, dh, date_range, "fp_events", outputs, tabs)
    frames = []
    combos = [(k, X, T) for k in RS.KS for X in RS.XS for T in RS.TS] + [(2.0, "X0", "T0")]
    for g, a_, b_ in usable:
        trk, bnd, how = RS.pair_boundary(units, track_of, a_, b_)
        for n in P.NS:
            for (k, X, T) in combos:
                f = FP.events_frame_fp(units, specs, conv, (g, a_, b_), n, k, X, T, bnd)
                if len(f):
                    frames.append(f.assign(boundary=bnd, track=trk))
    ev = pd.concat(frames, ignore_index=True)
    table(ev, "events.csv.gz")
    keys = ["k", "X", "T", "n"]
    table(FP.summarise_events(ev.assign(group="pooled (all groups)"), keys + ["group"]), "pooled.csv")
    table(FP.summarise_events(ev, keys + ["group"]), "per_group.csv")
    mi = ev[ev["group"].isin(["metals", "indices"])].assign(group="metals+indices")
    table(FP.summarise_events(mi, keys + ["group"]), "metals_indices.csv")
    table(FP.summarise_events(ev, keys + ["group", "pair"]), "per_pair.csv")
    # check against the earlier descriptive run P3-0103 (table treatment, the earlier function)
    chk = []
    p = TABLES / "b_P3-0103_events.csv.gz"
    if p.exists():
        old = pd.read_csv(p, comment="#")
        old = old[old["rule"] == "s3s"]
        kk = ["pair", "n", "k", "X", "T", "day"]
        m = old.merge(ev, on=kk, suffixes=("_old", "_new"))
        for c_old, c_new in (("gross_pct_old", "gross_pct_new"), ("financing_pct", "fin_table_old"), ("spread_pct_old", "spread_pct_new"), ("commission_pct_old", "commission_pct_new")):
            if c_old in m.columns and c_new in m.columns:
                chk.append({"column": c_old, "events_old": len(old), "events_new": len(ev), "matched": len(m), "max_abs_diff": float((m[c_old] - m[c_new]).abs().max())})
    table(pd.DataFrame(chk), "repro_check.csv")
    table(pd.DataFrame(lefts, columns=["group", "pair", "reason"]), "pairs_left_out.csv")
    runlog.finish_run(run, outputs, "ok", notes={"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "events": int(len(ev)), "counted": False, "loader_rules": RS.LOADER})
    print("RESULT %s events %d events" % (run.run_id, len(ev)))
    return run.run_id


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["events", "counted"])
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    if a.limit and not a.out:
        ap.error("--limit needs --out (smoke)")
    return main_counted(a) if a.mode == "counted" else main_events(a)


if __name__ == "__main__":
    main()
