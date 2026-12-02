#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase-1 inventory tables: inventory_symbols.csv, inventory_depth_summary.csv, inventory_quality.csv
and inventory_digest.md. Structural data only (counts and times from inventory_bars.tsv): no price is read.

    python build_inventory.py --repo /home/user/robertino-mt5-data --export mt5bot_export_quicktest
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p1_data_inventory.check_export import md_table  # noqa: E402

TFS = ["M1", "M5", "M15", "H1", "D1"]
CORE_TFS_DERIVED = {"M30": "M15", "H4": "H1"}
MONTH_S = 365.2425 * 86400 / 12.0
MIN_MONTHS = 36.0
MIN_SHARE_FAIL = 0.5       # PLAN s.4: "more than half of the core instruments fail"


def dev_months(first_time, last_pre):
    """Months of development data of a unit: from its first bar to the end of development
    (2022-11-30 23:59:59, i.e. validation start 2022-12-01 00:00), or to its last bar if earlier.
    A unit with no bar before the validation start has 0 months."""
    if first_time is None or pd.isna(first_time) or first_time >= dl.VALIDATION_FROM:
        return 0.0
    end = dl.VALIDATION_FROM if (last_pre is None or pd.isna(last_pre)) else min(float(last_pre) + 0.0,
                                                                              dl.VALIDATION_FROM)
    return max(0.0, (end - float(first_time)) / MONTH_S)


def short_history_decision(months_by_symbol, tf):
    """PLAN s.4 exactly: if, for a timeframe, MORE THAN HALF of the core instruments have less than
    36 months of development data, the short-history rule applies for that timeframe.
    months_by_symbol: months of every core instrument attempted for this timeframe (failed or empty = 0).
    Returns the inputs and the decision."""
    n = len(months_by_symbol)
    n_ok = int(sum(1 for m in months_by_symbol if m >= MIN_MONTHS))
    n_fail = n - n_ok
    share = (n_fail / n) if n else float("nan")
    applies = bool(n and n_fail > n * MIN_SHARE_FAIL)
    return {"tf": tf, "n_core_attempted": n, "n_core_ge36m": n_ok, "n_core_fail": n_fail,
            "fail_share": share, "short_history_rule": applies,
            "validation_period": "2023-12-01 .. 2025-11-30 (24 months), development ends 2023-11-30" if applies
            else "2022-12-01 .. 2025-11-30 (36 months), development ends 2022-11-30"}


def years_below_half(bpy_text):
    """From 'year:count;...' (pre-sealed bars). Full years = all years except the first and the last
    (partial). Returns (n_full_years, median_bars_full_years, [years with count < 0.5 * median])."""
    d = {}
    for part in str(bpy_text or "").split(";"):
        if ":" in part:
            y, c = part.split(":")
            d[int(y)] = int(c)
    ys = sorted(d)
    full = ys[1:-1]
    if not full:
        return 0, float("nan"), []
    med = float(np.median([d[y] for y in full]))
    return len(full), med, [y for y in ys if d[y] < 0.5 * med and y in full]


def build(repo, export_name, run, out_dir=None):
    out = Path(out_dir) if out_dir else run.dir
    out.mkdir(parents=True, exist_ok=True)
    issues = []
    st = dl.read_small(repo, export_name, "symbols_static.tsv")
    inv = dl.list_units(repo, export_name)
    sess = dl.read_small(repo, export_name, "sessions.tsv") if (dl.small_dir(repo, export_name) / "sessions.tsv").is_file() else pd.DataFrame()
    depth = dl.read_small(repo, export_name, "tick_depth.tsv") if (dl.small_dir(repo, export_name) / "tick_depth.tsv").is_file() else pd.DataFrame()
    tdays = dl.read_small(repo, export_name, "ticks_by_day.tsv") if (dl.small_dir(repo, export_name) / "ticks_by_day.tsv").is_file() else pd.DataFrame()
    date_range = dl.date_range_text(inv)
    footer = runlog.figure_footer(run.run_id, dl.data_hash(repo, export_name), date_range)

    # ---- per-unit months ----------------------------------------------------------------------
    inv["dev_months"] = [dev_months(f, l) if s == "done" and not pd.isna(f) else 0.0
                         for f, l, s in zip(inv["first_time"], inv["last_presealed_time"], inv["status"])]
    inv["has_data"] = (inv["status"] == "done") & (inv["n_presealed"] > 0)

    # ---- inventory_symbols.csv -------------------------------------------------------------------
    S = lambda c: st[c] if c in st.columns else pd.Series([""] * len(st))   # noqa: E731
    rows = pd.DataFrame({
        "symbol": st["name"], "tier": st["tier"], "top_group": st["top_group"], "path": S("SYMBOL_PATH"),
        "description": S("SYMBOL_DESCRIPTION"), "currency_base": S("SYMBOL_CURRENCY_BASE"),
        "currency_profit": S("SYMBOL_CURRENCY_PROFIT"), "currency_margin": S("SYMBOL_CURRENCY_MARGIN"),
        "calc_mode": S("SYMBOL_TRADE_CALC_MODE"), "contract_size": S("SYMBOL_TRADE_CONTRACT_SIZE"),
        "tick_size": S("SYMBOL_TRADE_TICK_SIZE"), "point": S("SYMBOL_POINT"), "digits": S("SYMBOL_DIGITS"),
        "volume_min": S("SYMBOL_VOLUME_MIN"), "volume_step": S("SYMBOL_VOLUME_STEP"),
        "volume_max": S("SYMBOL_VOLUME_MAX"), "stops_level": S("SYMBOL_TRADE_STOPS_LEVEL"),
        "freeze_level": S("SYMBOL_TRADE_FREEZE_LEVEL"), "swap_mode": S("SYMBOL_SWAP_MODE"),
        "swap_long": S("SYMBOL_SWAP_LONG"), "swap_short": S("SYMBOL_SWAP_SHORT"),
        "swap_3day": S("SYMBOL_SWAP_ROLLOVER3DAYS"), "margin_rate_initial_buy": S("margin_rate_initial_buy"),
        "margin_rate_maintenance_buy": S("margin_rate_maintenance_buy"),
        "margin_rate_initial_sell": S("margin_rate_initial_sell"),
        "margin_rate_maintenance_sell": S("margin_rate_maintenance_sell"),
        "trade_mode": S("SYMBOL_TRADE_MODE"), "file_name": S("file_name")})
    if len(sess):
        s2 = dl.numeric(sess, ["from_seconds", "to_seconds"])
        s2 = s2[s2["kind"] == "trade"]
        hrs = ((s2["to_seconds"] - s2["from_seconds"]) / 3600.0).groupby(s2["symbol"]).sum()
        rows["trade_hours_per_week"] = rows["symbol"].map(hrs)
    else:
        rows["trade_hours_per_week"] = np.nan
        issues.append("sessions.tsv missing: trade_hours_per_week empty")
    for tf in TFS:
        g = inv[inv["tf"] == tf].set_index("symbol")
        rows["first_%s" % tf] = rows["symbol"].map(
            lambda s, g=g: dl.epoch_text(g.at[s, "first_time"], True) if s in g.index and g.at[s, "has_data"] else "")
        rows["n_%s" % tf] = rows["symbol"].map(lambda s, g=g: g.at[s, "n_presealed"] if s in g.index else np.nan)
        rows["devmonths_%s" % tf] = rows["symbol"].map(
            lambda s, g=g: round(g.at[s, "dev_months"], 1) if s in g.index else np.nan)
    if len(depth):
        d = depth.set_index("symbol")
        rows["tick_first"] = rows["symbol"].map(lambda s: d.at[s, "first_tick_text"] if s in d.index else "")
        rows["tick_depth_note"] = rows["symbol"].map(lambda s: d.at[s, "error"] if s in d.index else "")
    else:
        rows["tick_first"], rows["tick_depth_note"] = "", ""
    if len(tdays):
        td = dl.numeric(tdays, ["n_ticks"])
        rows["tick_days_covered"] = rows["symbol"].map(td[td["n_ticks"] > 0].groupby("symbol").size()).fillna(0).astype(int)
    else:
        rows["tick_days_covered"] = np.nan
    rows.to_csv(out / "inventory_symbols.csv", index=False)

    # ---- inventory_depth_summary.csv -----------------------------------------------------------------
    drows, decisions = [], []
    for tier in ("core", "bulk"):
        for tf in TFS:
            g = inv[(inv["tier"] == tier) & (inv["tf"] == tf)]
            if len(g) == 0:
                continue
            m = g["dev_months"].astype(float)
            row = {"tier": tier, "tf": tf, "n_attempted": len(g), "n_with_data": int(g["has_data"].sum()),
                   "median_dev_months": m.median(), "q1_dev_months": m.quantile(.25),
                   "q3_dev_months": m.quantile(.75), "n_ge36": int((m >= MIN_MONTHS).sum()),
                   "share_ge36": float((m >= MIN_MONTHS).mean()),
                   "months_basis": "dev months per unit; failed or empty units count as 0"}
            if tier == "core":
                dec = short_history_decision(list(m), tf)
                decisions.append(dec)
                row.update(n_core_attempted=dec["n_core_attempted"], n_core_ge36m=dec["n_core_ge36m"],
                           n_core_fail=dec["n_core_fail"], fail_share=dec["fail_share"],
                           short_history_rule=dec["short_history_rule"], validation_period=dec["validation_period"])
            drows.append(row)
    dsum = pd.DataFrame(drows)
    dsum.to_csv(out / "inventory_depth_summary.csv", index=False)

    # ---- inventory_quality.csv --------------------------------------------------------------------------
    q = []
    for r in inv.itertuples():
        nfull, med, weak = years_below_half(r.bars_per_year) if r.status == "done" else (0, np.nan, [])
        q.append({"symbol": r.symbol, "tier": r.tier, "tf": r.tf, "status": r.status,
                  "n_presealed": r.n_presealed, "largest_gap_s": r.largest_gap_s,
                  "largest_gap_days": (r.largest_gap_s / 86400.0) if not pd.isna(r.largest_gap_s) else np.nan,
                  "bars_per_year": r.bars_per_year, "n_full_years": nfull, "median_bars_full_year": med,
                  "years_below_half_median": ";".join(str(y) for y in weak), "load_code": r.load_code,
                  "load_seconds": r.load_seconds, "n_float_blocks": r.n_float_blocks})
    quality = pd.DataFrame(q)
    quality.to_csv(out / "inventory_quality.csv", index=False)

    # ---- digest -------------------------------------------------------------------------------------------
    L = ["# Inventory digest - %s" % export_name, "",
         "- run ID: %s" % run.run_id, "- data hash: %s" % dl.data_hash(repo, export_name),
         "- date range of data described: %s" % date_range, "- cost model: %s" % dl.COST_MODEL,
         "- structural data only (counts and times); no prices were read", "",
         "## Units", "",
         md_table(inv.groupby(["tier", "tf", "status"]).size().reset_index(name="units")), "",
         "## Development depth (months from first bar to 2022-11-30; failed or empty units count as 0)", "",
         md_table(dsum[["tier", "tf", "n_attempted", "n_with_data", "median_dev_months", "q1_dev_months",
                        "q3_dev_months", "n_ge36", "share_ge36"]], "%.2f"), "",
         "## PLAN section 4 short-history decision (core instruments only)", "",
         "Rule as written: if, for a timeframe, more than half of the core instruments have less than 36 months "
         "of development data, validation for that timeframe is 2023-12-01 .. 2025-11-30 and development ends "
         "2023-11-30. Denominator: core instruments with an inventory row for that timeframe (attempted); "
         "a failed or empty unit counts as failing.", "",
         md_table(pd.DataFrame(decisions), "%.3f"), "",
         "M30 and H4 are resampled from M15 and H1: the decision for M15 and H1 applies to them.", ""]
    weak = quality[quality["years_below_half_median"] != ""]
    L += ["## Units with a year of fewer than half the median bars of their full years: %d" % len(weak), "",
          md_table(weak[["symbol", "tf", "median_bars_full_year", "years_below_half_median"]].head(30)), "",
          "## Largest gaps (top 15 by days)", "",
          md_table(quality.sort_values("largest_gap_days", ascending=False)[
              ["symbol", "tf", "largest_gap_days"]].head(15), "%.1f"), "", "---", footer, ""]
    (out / "inventory_digest.md").write_text("\n".join(L), encoding="utf-8")
    outputs = ["inventory_symbols.csv", "inventory_depth_summary.csv", "inventory_quality.csv",
               "inventory_digest.md"]
    return {"outputs": outputs, "decisions": decisions, "issues": issues, "date_range": date_range,
            "n_symbols": len(rows), "inv": inv, "footer": footer}


def run_inventory(repo, export_name, runs_root=None, study_dir=None):
    run = runlog.new_run("P1", script="research/p1_data_inventory/build_inventory.py",
                         args=["--repo", str(repo), "--export", export_name],
                         data_hash=dl.data_hash(repo, export_name), export_name=export_name, runs_root=runs_root)
    try:
        res = build(repo, export_name, run)
    except Exception as e:
        runlog.finish_run(run, [], status="crashed", notes="%s: %s" % (type(e).__name__, e))
        raise
    runlog.finish_run(run, res["outputs"], notes={"decisions": res["decisions"], "issues": res["issues"]})
    if study_dir:
        import shutil
        t = Path(study_dir) / "tables"
        t.mkdir(parents=True, exist_ok=True)
        for f in res["outputs"]:
            shutil.copy2(run.dir / f, t / f)
    return run, res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=dl.DEFAULT_REPO)
    ap.add_argument("--export", default="mt5bot_export_quicktest")
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--study-dir", default=str(HERE))
    a = ap.parse_args(argv)
    run, res = run_inventory(a.repo, a.export, a.runs_root, a.study_dir)
    print("inventory run %s: %d symbols, tables in %s" % (run.run_id, res["n_symbols"], run.dir))
    for d in res["decisions"]:
        print("  %s: %d/%d core fail 36 months -> short-history rule %s" % (
            d["tf"], d["n_core_fail"], d["n_core_attempted"], "APPLIES" if d["short_history_rule"] else "not needed"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
