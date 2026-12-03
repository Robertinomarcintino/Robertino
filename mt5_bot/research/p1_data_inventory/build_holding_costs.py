"""Holding-cost sheet (owner request O-011): what a position costs over a day, a week and a month,
and how that compares with how far the price typically moves over the same time.

Inputs: symbols_static.tsv (swap rates, swap mode, weekday multipliers, margin rates: today's values
on the demo account), tables/cost_map.csv (spread + published commission, run P1-0012), development
D1 bars (to 2022-11-30) for the reference price and for typical moves. Nothing after 2022-11-30 is
read. Swap conventions used: mode 1 = points per night; modes 5 and 6 = annual interest in percent
of position value, divided by 360 per night; other modes are reported as "not calculated".
These conventions are confirmed by the Strategy Tester bench for points mode only (open issue I-002).

Usage: python build_holding_costs.py [--repo ...] [--export mt5bot_export]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402

DAYS = ["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"]
LIMIT = 0.15  # PLAN section 5: cost above 15% of the typical move is not affordable


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="/home/user/robertino-mt5-data")
    ap.add_argument("--export", default="mt5bot_export")
    a = ap.parse_args()
    st = pd.read_csv(Path(a.repo) / a.export / "small" / "symbols_static.tsv", sep="\t")
    cm = pd.read_csv(HERE / "tables" / "cost_map.csv")
    cm = cm[cm["tf"] == "D1"].set_index("symbol")
    tracks = pd.read_csv(HERE.parents[1] / "reports" / "universe_tracks.csv").set_index("symbol")
    h = dl.data_hash(a.repo, a.export)
    run = runlog.new_run("P1", script="research/p1_data_inventory/build_holding_costs.py",
                         args=sys.argv[1:], data_hash=h, export_name=a.export)
    rows = []
    for r in st.itertuples(index=False):
        sym = r.name
        if sym not in cm.index or sym not in tracks.index:
            continue
        try:
            df = dl.load_bars(a.repo, a.export, "D1", r.file_name, period="development")
        except Exception:
            continue
        if df is None or len(df) < 250:
            continue
        c = df["close"].to_numpy(dtype=float)
        px = c[-1]
        if not (px > 0):
            continue

        def typ(k):
            with np.errstate(divide="ignore", invalid="ignore"):
                x = np.abs(c[k:] / c[:-k] - 1.0)
            x = x[np.isfinite(x)]
            return float(np.median(x)) if len(x) else np.nan

        point = float(r.SYMBOL_POINT)
        cost_pts = cm.at[sym, "cost_points"]
        entry_exit = cost_pts * point / px if np.isfinite(cost_pts) else np.nan
        mult = [getattr(r, "SYMBOL_SWAP_" + d) for d in DAYS]
        nights_week = float(np.nansum(mult)) if np.isfinite(np.nansum(mult)) and np.nansum(mult) > 0 else 7.0
        mode = int(r.SYMBOL_SWAP_MODE)

        def night(rate):
            # cost per night as a fraction of position value; positive = you pay
            if mode == 1:
                return -rate * point / px
            if mode in (5, 6):
                return -rate / 100.0 / 360.0
            if mode == 0:
                return 0.0
            return np.nan

        nl, ns = night(float(r.SYMBOL_SWAP_LONG)), night(float(r.SYMBOL_SWAP_SHORT))
        mr = float(r.margin_rate_initial_buy) if np.isfinite(r.margin_rate_initial_buy) and r.margin_rate_initial_buy > 0 else np.nan
        d = {"symbol": sym, "asset_class": tracks.at[sym, "asset_class"], "track": tracks.at[sym, "track"],
             "leverage": 1.0 / mr if np.isfinite(mr) else np.nan,
             "commission_basis": cm.at[sym, "ratio_basis"],
             "entry_exit_pct": 100 * entry_exit,
             "swap_mode": mode, "nights_per_week": nights_week,
             "hold_long_week_pct": 100 * nl * nights_week, "hold_short_week_pct": 100 * ns * nights_week,
             "typ_move_1d_pct": 100 * typ(1), "typ_move_1w_pct": 100 * typ(5), "typ_move_1m_pct": 100 * typ(21)}
        for label, weeks, tm in (("1d", 1.0 / nights_week, typ(1)), ("1w", 1.0, typ(5)), ("1m", 30.0 / 7.0, typ(21))):
            for side, n in (("long", nl), ("short", ns)):
                total = entry_exit + n * nights_week * weeks
                d["breakeven_%s_%s_pct" % (side, label)] = 100 * total
                d["cost_share_%s_%s" % (side, label)] = total / tm if tm and tm > 0 else np.nan
        for label in ("1w", "1m"):
            pair = [d["cost_share_long_" + label], d["cost_share_short_" + label]]
            key = "verdict_week" if label == "1w" else "verdict_month"
            if not all(np.isfinite(v) for v in pair):
                d[key] = "not calculated"
            elif max(pair) <= LIMIT:
                d[key] = "ok both sides"
            elif min(pair) <= LIMIT:
                d[key] = "ok one side only"
            else:
                d[key] = "too costly"
        rows.append(d)
    out = pd.DataFrame(rows)
    p = HERE / "tables" / "holding_costs.csv"
    out.to_csv(p, index=False)
    runlog.finish_run(run, outputs=[p], notes="swap rates are today's demo values; reference price = last development close")
    print("run", run["run_id"], "data hash", h[:16], "symbols", len(out))
    print(out.groupby(["asset_class", "verdict_month"]).size().unstack(fill_value=0).to_string())
    print(out.groupby("swap_mode").size().to_string())


if __name__ == "__main__":
    main()
