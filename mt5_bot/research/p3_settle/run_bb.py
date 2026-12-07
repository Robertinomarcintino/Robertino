# -*- coding: utf-8 -*-
"""s3bb runner (definition: research/p3_settle/readings_3bb.txt; frozen addendum 21 once the lead has written it).
    python research/p3_settle/run_bb.py --make-list OUT.json
    python research/p3_settle/run_bb.py --rehearse DIR         bars before 2022-01-01 ONLY; writes only under DIR; no run ID; nothing registered; COUNTS ONLY
    python research/p3_settle/run_bb.py --period exact --addendum-id ID --list LIST.json --sha256 HEX --periods-that-must-pass 1,2,3|2,3
The real mode refuses unless: bb_lib.ADDENDUM_SHA256 is set and equals the addendum file's SHA-256; the list file is byte for byte the list this code makes and has the given SHA-256; the open
marker of the addendum id exists (not spent) and names that list SHA-256 and that addendum SHA-256. It opens a run record, reads the bars through the gated loader, writes the tables of item 13,
the pass flags of item 14, the counted random comparison of item 15, and spends the marker at the end."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.p3_settle import ba_lib as BL  # noqa: E402
from research.p3_settle import bb_lib as BB  # noqa: E402
from research.p3_settle import verify_independent_bb as VI  # noqa: E402

SCRIPT = "research/p3_settle/run_bb.py"
TABLES = HERE / "tables"
STATE_DIR = None              # gate state directory; None = the real one (tests pass a temporary folder)
LATE_LIMIT = 1640995200        # 2022-01-01: rehearsals never see a bar from here on


class Refusal(RuntimeError):
    pass


# ------------------------------------------------------------------------------------------ frozen things, data
def assert_frozen_bb() -> dict:
    """M1 rules string and part-boundary file as in s3ba (no data hash: the rehearsal does not need it)."""
    from research.p3_settle import common_st as CS
    r = hashlib.sha256(BL.m1loader.M1_RULES.encode()).hexdigest()
    assert r == CS.M1_RULES_SHA, "M1 rules changed: %s" % r
    return {"m1_rules_sha256": r, "readings_3bb_sha256": BL.sha256_file(BB.READINGS)}


def load_discovery_cocoa() -> BL.BaData:
    from research.p3_settle import common_st as CS
    d = BL.from_sym(CS.Sym("Cocoa"))
    assert int(d.t.max()) < LATE_LIMIT, "bars from 2022-01-01 on are loaded"
    return d


def parse_must(text: str) -> tuple:
    try:
        v = tuple(sorted({int(x) for x in str(text).split(",")}))
    except ValueError:
        raise Refusal("--periods-that-must-pass must look like 1,2,3 or 2,3")
    if v not in ((1, 2, 3), (2, 3)):
        raise Refusal("--periods-that-must-pass must be 1,2,3 or 2,3, not %r" % (text,))
    return v


def check_real_mode(addendum_id: str, list_path, sha256: str, must_text: str, state_dir=None) -> dict:
    """all refusals of the real mode, in order; returns the open marker. Reads no bar."""
    from tester import gate
    must = parse_must(must_text)
    if BB.ADDENDUM_SHA256 is None:
        raise Refusal("ADDENDUM_SHA256 is None: the addendum is not frozen, the real run is refused")
    if not BB.ADDENDUM_FILE.is_file() or BL.sha256_file(BB.ADDENDUM_FILE) != BB.ADDENDUM_SHA256:
        raise Refusal("the addendum file is missing or its SHA-256 differs from ADDENDUM_SHA256")
    lp = Path(list_path)
    if not lp.is_file():
        raise Refusal("list file %s does not exist" % lp)
    ls = BL.sha256_file(lp)
    if ls != str(sha256).lower():
        raise Refusal("the list file's SHA-256 is %s, not the one given" % ls)
    if lp.read_bytes() != BB.list_bytes(BB.make_list()):
        raise Refusal("the list file is not the list this code makes (make-list)")
    try:
        marker = gate.exact_open_marker(state_dir, addendum_id)
    except gate.GateRefusal as e:
        raise Refusal("marker: %s" % e)
    if marker.get("list_sha256") != ls:
        raise Refusal("the open marker names another list (SHA-256 %s)" % marker.get("list_sha256"))
    if marker.get("addendum_sha256") != BB.ADDENDUM_SHA256:
        raise Refusal("the open marker names another addendum file")
    marker = dict(marker)
    marker["_must"] = must
    return marker


# ------------------------------------------------------------------------------------------ computation (no writing)
def simulate_all(d: BL.BaData, g_list=BB.GS) -> dict:
    """{variant id: (Defn, mirror, frame, sessions table)}: colour trades (counted) with the alternative-side columns, and the mirror trades (not counted)."""
    out = {}
    for g in g_list:
        st = BB.build_sessions_bb(d, g)
        sx = BB.build_structure_bb(d)
        for e in BB.EXITS:
            df = BB.Defn(g, e)
            col = BB.simulate_pair(d, st, sx, df, 1)
            mir = BB.simulate_pair(d, st, sx, df, -1)
            out[BB.vid(df, False)] = (df, False, BL.alt_columns(col, mir), st)
            out[BB.vid(df, True)] = (df, True, mir, st)
    return out


def period_stats(f: pd.DataFrame) -> dict:
    n = len(f)
    row = {"n": n}
    if n == 0:
        return row
    R = f["R"].to_numpy(float)
    t, m = BB.weekly_t_mean(f["entry_time"], R)
    tz, mz = BB.weekly_t_mean(f["entry_time"], f["R_zero"])
    nights = f["nights"].to_numpy()
    row.update({"buys": int((f["side"] > 0).sum()), "sells": int((f["side"] < 0).sum()), "winners": int((R > 0).sum()), "mean_R_net": m, "weekly_t_net": t, "mean_R_zero": mz, "weekly_t_zero": tz,
                "mean_hold_h": float(f["hold_h"].mean()), "median_hold_h": float(f["hold_h"].median()), "mean_nights": float(nights.mean()), "nights_0": int((nights == 0).sum()),
                "nights_1": int((nights == 1).sum()), "nights_2": int((nights == 2).sum()), "nights_3": int((nights == 3).sum()), "nights_4plus": int((nights >= 4).sum()),
                "passes_period_rule": BB.period_passes(n, m, t)})
    for nm in BB.REASON_NAMES:
        row["exit_" + nm] = int((f["exit_reason"] == nm).sum())
    return row


def by_period_table(allv: dict) -> pd.DataFrame:
    rows = []
    for v, (df, mir, f, _st) in allv.items():
        for per in (1, 2, 3):
            rows.append({"variant_id": v, "counted": not mir, "g": "G%d" % df.g, "exit": df.exit, "period": per, **period_stats(f[f["period"] == per])})
    return pd.DataFrame(rows)


def by_year_table(allv: dict) -> pd.DataFrame:
    rows = []
    for v, (df, mir, f, _st) in allv.items():
        for (per, year), g in f.groupby(["period", "year"]):
            t, m = BB.weekly_t_mean(g["entry_time"], g["R"])
            rows.append({"variant_id": v, "counted": not mir, "period": int(per), "year": int(year), "n": len(g), "mean_R_net": m, "mean_R_zero": float(g["R_zero"].mean()),
                         "winners": int((g["R"] > 0).sum()), "mean_pct_net": float(g["pct"].mean())})
    return pd.DataFrame(rows).sort_values(["variant_id", "period", "year"], kind="stable").reset_index(drop=True)


def pass_and_luck_table(allv: dict, must: tuple, n_sets: int) -> pd.DataFrame:
    """[14] [15] one row per counted definition: the period results, pass of the period rule, whether it passes (all periods that must pass), the random comparison and its luck number."""
    rows = []
    for v, (df, mir, f, _st) in allv.items():
        if mir:
            continue
        rs = BB.random_sets(f, v, n_sets)
        row = {"variant_id": v, "periods_that_must_pass": ",".join(str(p) for p in must), "seed": BB.seed_of(v), "n_sets": n_sets}
        for per in (1, 2, 3):
            row.update({"n_p%d" % per: rs[per]["n"], "passes_rule_p%d" % per: rs[per]["own_pass"], "random_sets_passing_p%d" % per: rs[per]["passes"],
                        "luck_share_p%d" % per: BB.luck_share(rs[per]["passes"], n_sets, rs[per]["n"])})
        row["passes_required_periods"] = all(rs[p]["own_pass"] for p in must)
        row["luck_of_definition"] = BB.luck_of_definition(rs, must, n_sets)
        rows.append(row)
    return pd.DataFrame(rows)


def luck_summary(pl: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame([{"definitions": len(pl), "passed": int(pl["passes_required_periods"].sum()), "expected_by_luck": float(pl["luck_of_definition"].sum()),
                          "periods_that_must_pass": pl["periods_that_must_pass"].iloc[0] if len(pl) else ""}])


def second_build_table(d, allv: dict) -> pd.DataFrame:
    """[17] every trade of the 16 definitions and 16 mirrors, net and zero-cost, computed again by verify_independent_bb on the same bars and compared field by field (tolerance 1e-9).
    Lead's addition: made INSIDE the one real run, because the bars from 2022-01-01 on may not be read again once the marker is spent."""
    plain = VI.Plain(d)
    sx = BB.build_structure_bb(d)
    rows = []
    for g in BB.GS:
        st = next(x[3] for x in allv.values() if x[0].g == g)
        for e in BB.EXITS:
            for mir in (False, True):
                for cost in ("net", "zero"):
                    f = BB.simulate(d, st, sx, BB.Defn(g, e), -1 if mir else 1, None, cost)
                    r = VI.compare_trades(f, VI.trades(d, (g, e), -1 if mir else 1, None, cost, plain))
                    rows.append({"variant_id": BB.vid(BB.Defn(g, e), mir), "cost_pass": cost, "trades_compared": int(r["compared"]), "rows_that_differ": int(r["differ"]),
                                 "only_in_engine": int(r["only_in_engine"]), "only_in_second_build": int(r["only_in_independent"])})
    return pd.DataFrame(rows)


def trades_all(allv: dict) -> pd.DataFrame:
    fr = []
    for v, (df, mir, f, _st) in allv.items():
        g = f.drop(columns=["i"], errors="ignore").copy()
        g.insert(0, "counted", not mir)
        g.insert(0, "variant_id", v)
        fr.append(g)
    return pd.concat(fr, ignore_index=True)


def no_trade_table(allv: dict) -> pd.DataFrame:
    rows = []
    for g in BB.GS:
        st = next(x[3] for x in allv.values() if x[0].g == g)
        rows.append({"g": "G%d" % g, **BB.no_trade_counts(st)})
    return pd.DataFrame(rows)


def write_gz_csv(df: pd.DataFrame, path: Path, footer: str):
    with gzip.open(path, "wt", encoding="utf-8", newline="\n") as fh:
        fh.write("# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.10g"))


# ------------------------------------------------------------------------------------------ the real run
def run_exact(a) -> str:
    """The one real run. Order: all refusals, run record, start line in the gate's starts file, gated bars, computation, tables, spend the marker."""
    from research.common import runlog
    from research.p3_setups import run_stage3 as R3
    from tester import gate
    t0 = time.time()
    marker = check_real_mode(a.addendum_id, a.list, a.sha256, a.periods_that_must_pass, STATE_DIR)
    must = marker.pop("_must")
    frozen = assert_frozen_bb()
    marker_dir = (Path(STATE_DIR) / "markers") if STATE_DIR else None
    if STATE_DIR is None:
        dh = BL.m1loader.m1_data_hash()
    else:
        dh = "0" * 64
    TABLES.mkdir(parents=True, exist_ok=True)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export_m1")
    run["study"] = "S3bb"
    run["counted"] = True
    run["addendum_id"] = a.addendum_id
    run["periods_that_must_pass"] = list(must)
    run.update(frozen)
    gate.record_exact_start(STATE_DIR, a.addendum_id, marker["list_sha256"], run.run_id)
    outputs = []
    try:
        df_bars = BB.load_m1_gated("Cocoa", a.addendum_id, marker_dir) if a.bars is None else a.bars
        d = BB.data_from_df(df_bars, "Cocoa") if a.data is None else a.data
        assert int(d.t.max()) < BL.m1loader.SEALED_FROM
        last = pd.Timestamp(int(d.t.max()), unit="s").date()
        footer = (runlog.figure_footer(run.run_id, dh, "%s .. %s (exact)" % (pd.Timestamp(int(d.t.min()), unit="s").date(), last)) + " | M1 rules v1 | cost model %s | 3bb, 16 counted definitions | "
                  "periods that must pass: %s | addendum %s | list sha256 %s" % (BL.cost_model_name(), ",".join(str(p) for p in must), a.addendum_id, marker["list_sha256"][:16]))

        def table(df, name):
            p = TABLES / ("bb_%s_%s" % (run.run_id, name))
            R3.write_table(df, p, footer)
            outputs.append(str(p))
        allv = simulate_all(d)
        print("simulated", round(time.time() - t0, 1), flush=True)
        bp = by_period_table(allv)
        pl = pass_and_luck_table(allv, must, a.n_sets)
        p = TABLES / ("bb_%s_trades_all_definitions.csv.gz" % run.run_id)
        write_gz_csv(trades_all(allv), p, footer)
        outputs.append(str(p))
        table(bp, "definitions_by_period.csv.gz")
        table(by_year_table(allv), "by_year.csv.gz")
        table(pl, "pass_and_random_comparison.csv")
        table(luck_summary(pl), "passed_vs_expected_by_luck.csv")
        sb = second_build_table(d, allv)
        print("second build compared", round(time.time() - t0, 1), flush=True)
        table(sb, "second_build_comparison.csv")
        table(no_trade_table(allv), "sessions_without_trade_by_reason.csv")
        sm = summary_text(run.run_id, must, pl, bp, footer)
        p = TABLES / ("bb_%s_summary.txt" % run.run_id)
        p.write_text(sm, encoding="utf-8")
        outputs.append(str(p))
        gate.spend_exact(STATE_DIR, a.addendum_id, run.run_id)
        runlog.finish_run(run, outputs, "ok", notes={"wall_seconds": round(time.time() - t0, 1), "n_definitions_counted": 16, "passed": int(pl["passes_required_periods"].sum()),
                                                    "expected_by_luck": float(pl["luck_of_definition"].sum()), "periods_that_must_pass": list(must),
                                                    "second_build_trades_compared": int(sb["trades_compared"].sum()), "second_build_rows_that_differ": int(sb["rows_that_differ"].sum()),
                                                    "second_build_sessions_in_one_build_only": int(sb["only_in_engine"].sum() + sb["only_in_second_build"].sum()), **frozen})
    except BaseException:
        runlog.finish_run(run, outputs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise
    print(sm)
    print("RESULT", run.run_id, "wall", round(time.time() - t0, 1))
    return run.run_id


def summary_text(run_id, must, pl, bp, footer) -> str:
    L = ["s3bb summary   run %s   (facts only; all numbers are in the tables of this run)" % run_id,
         "periods that must pass: %s" % ",".join(str(p) for p in must),
         "counted definitions %d | passed %d | expected by luck %.3f" % (len(pl), int(pl["passes_required_periods"].sum()), float(pl["luck_of_definition"].sum())),
         "per period, counted definitions that pass the period rule: " + ", ".join("P%d %d" % (per, int(pl["passes_rule_p%d" % per].sum())) for per in (1, 2, 3)),
         "trades per period (G2 / G4, exit E0): " + "; ".join("P%d %s" % (per, "/".join(str(int(bp[(bp["variant_id"] == BB.vid(BB.Defn(g, "E0"))) & (bp["period"] == per)]["n"].iloc[0])) for g in BB.GS)) for per in (1, 2, 3)),
         "", footer]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------ rehearsal: counts only
def rehearse(out_dir, d: BL.BaData = None, check: bool = True) -> dict:
    """Writes ONLY under out_dir (rehearsal.txt). No run ID, no registry, no marker, nothing from 2022-01-01 on, no price, no R, no win rate. `d` = data container (default: real discovery cocoa)."""
    t0 = time.time()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    real_discovery = d is None
    if d is None:
        assert_frozen_bb()
        d = load_discovery_cocoa()
    assert int(d.t.max()) < LATE_LIMIT, "the rehearsal never reads bars from 2022-01-01 on"
    lines = []

    def say(s=""):
        lines.append(s)
        print(s, flush=True)
    say("s3bb rehearsal (counts only; bars before 2022-01-01 only; no run ID; nothing registered)")
    st0 = BB.build_sessions_bb(d, 2)
    valid = st0[st0["status"] != "short"]
    say("bars %d, first %s, last %s" % (len(d.t), pd.Timestamp(int(d.t[0]), unit="s"), pd.Timestamp(int(d.t[-1]), unit="s")))
    say("sessions %d | with >= 300 bars %d | shorter %d | window kind (valid): early %d, late %d" % (len(st0), len(valid), int((st0["status"] == "short").sum()), int((valid["kind"] == "early").sum()),
                                                                                              int((valid["kind"] == "late").sum())))
    if real_discovery:
        df_bars = BL.m1loader.load_m1_bars("Cocoa", period="discovery")
        d2 = BB.data_from_df(df_bars, "Cocoa")
        same = all(np.array_equal(getattr(d, k), getattr(d2, k), equal_nan=True) for k in ("t", "o", "h", "l", "c", "v", "sp", "M", "W", "CP", "D_q")) and d.comm == d2.comm
        say("data built by the gated-path function (data_from_df) from the discovery frame equals the Sym build: %s" % same)
    allv = simulate_all(d)
    for g in BB.GS:
        st = next(x[3] for x in allv.values() if x[0].g == g)
        c = BB.no_trade_counts(st)
        say("G%d sessions by status: " % g + ", ".join("%s %d" % (k, c[k]) for k in ("ok", "no_window_bar", "no_spike", "no_colour", "no_next_session", "no_bar_before_next_window", "short")))
        p = st[st["p"] >= 0]
        for k in ("early", "late"):
            m = ((d.t[p.loc[p["kind"] == k, "p"].to_numpy()] % 86400) // 60).astype(int)
            vc = pd.Series(m).value_counts().sort_index()
            say("  minute of P, %s window: " % k + ", ".join("%02d:%02d %d" % (x // 60, x % 60, n) for x, n in vc.items()))
        say("  buys %d, sells %d among the sessions with a trade; trades per period: %s" % (int(((st["status"] == "ok") & (st["colour"] > 0)).sum()), int(((st["status"] == "ok") & (st["colour"] < 0)).sum()),
                                                                                           ", ".join("P%d %d" % (per, int(((st["status"] == "ok") & (st["period"] == per)).sum())) for per in (1, 2, 3))))
    say("")
    say("trades and exit reasons per definition (net pass; colour rows, then mirror rows)")
    say("%-24s %6s %s" % ("variant", "trades", " ".join("%11s" % n for n in BB.REASON_NAMES)))
    for v, (df, mir, f, _st) in allv.items():
        say("%-24s %6d %s" % (v.replace("-M1-cocoa", ""), len(f), " ".join("%11d" % int((f["exit_reason"] == n).sum()) for n in BB.REASON_NAMES)))
    cmp_rows = []
    tot = {"compared": 0, "differ": 0, "only": 0}
    if check:
        plain = VI.Plain(d)
        for g in BB.GS:
            st = next(x[3] for x in allv.values() if x[0].g == g)
            sx = BB.build_structure_bb(d)
            for e in BB.EXITS:
                for mir in (False, True):
                    for cost in ("net", "zero"):
                        f = BB.simulate(d, st, sx, BB.Defn(g, e), -1 if mir else 1, None, cost)
                        pt = VI.trades(d, (g, e), -1 if mir else 1, None, cost, plain)
                        r = VI.compare_trades(f, pt)
                        cmp_rows.append((BB.vid(BB.Defn(g, e), mir), cost, r))
                        tot["compared"] += r["compared"]
                        tot["differ"] += r["differ"]
                        tot["only"] += r["only_in_engine"] + r["only_in_independent"]
        say("")
        say("comparison of bb_lib with verify_independent_bb (all fields, tolerance 1e-9): variants x passes %d, trades compared %d, rows that differ %d, sessions in one build only %d" % (
            len(cmp_rows), tot["compared"], tot["differ"], tot["only"]))
        for v, cost, r in cmp_rows:
            if r["differ"] or r["only_in_engine"] or r["only_in_independent"]:
                say("  DIFFERENCE %s %s: %s" % (v, cost, r))
    say("wall seconds %.0f" % (time.time() - t0))
    (out_dir / "rehearsal.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"differ": tot["differ"], "compared": tot["compared"], "only_in_one": tot["only"], "lines": lines}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--make-list", metavar="OUT.json")
    ap.add_argument("--rehearse", metavar="DIR")
    ap.add_argument("--period", choices=("exact",))
    ap.add_argument("--addendum-id")
    ap.add_argument("--list")
    ap.add_argument("--sha256")
    ap.add_argument("--periods-that-must-pass")
    ap.add_argument("--n-sets", type=int, default=BB.N_SETS)
    a = ap.parse_args(argv)
    a.bars = None
    a.data = None
    if a.make_list:
        Path(a.make_list).write_bytes(BB.list_bytes(BB.make_list()))
        print("list written:", a.make_list, "sha256", BL.sha256_file(a.make_list))
        return None
    if a.rehearse:
        return rehearse(a.rehearse)
    if a.period == "exact":
        missing = [k for k in ("addendum_id", "list", "sha256", "periods_that_must_pass") if not getattr(a, k)]
        if missing:
            ap.error("real mode needs --" + ", --".join(m.replace("_", "-") for m in missing))
        return run_exact(a)
    ap.error("give --make-list, --rehearse or --period exact")


if __name__ == "__main__":
    main()
