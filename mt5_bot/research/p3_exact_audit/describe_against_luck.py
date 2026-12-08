# -*- coding: utf-8 -*-
"""Description of a finished run of the exact-indicator track against its own random comparison, as one logged run. Nothing is counted toward N: no setup is tested, no candle is read; only the stored
tables of the described run are read (trades, unit-zone rows, luck table) and the frozen unit list.
Question answered (owner, O-215): did the setups do better or worse than random entries with the same direction mix, stop sizes and holding times, and where do the trades end?
Tables written (research/p3_exact_audit/tables/describe_<RUN>_of_<DESCRIBED>_*.csv):
  A  per zone: every unit with enough trades, its weekly t against the mean and spread of the weekly t of its own random sets
  B  per zone and side: trades, winners, mean R; per zone and exit reason: share and mean R
  C  stopped trades: how soon after the entry the stop was hit
  D  per zone and exit frame (standard stop / the indicator's own levels)
  E  very large single results (|R| of 20 and more): how many, on which instruments, and the pooled mean R per zone and side with and without them
  F  per instrument, zone and side: trades, mean R, median R
Usage: python -m research.p3_exact_audit.describe_against_luck <described run dir> <units.json> <list sha256>"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.api.types import union_categoricals

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import runlog            # noqa: E402
from research.p3_exact import data as DATA     # noqa: E402

SCRIPT = "research/p3_exact_audit/describe_against_luck.py"
STOPS = ("stop", "gap_stop")
LARGE_R = 20.0          # a description threshold only; no rule of any list uses it


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


TRADE_USECOLS = ["unit_id", "t_entry", "t_exit", "side", "r_after_commission", "exit_reason", "zone"]


def read_trades(path, chunk: int = 2_000_000) -> pd.DataFrame:
    """The per-trade file of a run, zones 1 to 3 only, read in chunks: only the columns this description uses, unit ids and exit reasons held as categories
    (categories sorted, so a group-by gives the same order as on the strings). The same rows and values as reading the whole file and keeping zones 1 to 3
    (I-067: a list of 27.8 million trades does not fit in memory as strings)."""
    frames, uid, why = [], [], []
    for ch in pd.read_csv(path, comment="#", usecols=TRADE_USECOLS, chunksize=chunk):
        ch = ch[ch["zone"].isin([1, 2, 3])]
        uid.append(pd.Categorical(ch["unit_id"].astype(object)))
        why.append(pd.Categorical(ch["exit_reason"].astype(object)))
        frames.append(ch.drop(columns=["unit_id", "exit_reason"]))
    if not frames:
        return pd.DataFrame(columns=TRADE_USECOLS)
    tr = pd.concat(frames, ignore_index=True)
    tr["unit_id"] = union_categoricals(uid, sort_categories=True)
    tr["exit_reason"] = union_categoricals(why, sort_categories=True)
    return tr


def by_unit_category(tr: pd.DataFrame, of_unit) -> pd.Categorical:
    """A per-trade category from a function of the unit id, computed once per distinct unit (sorted categories; a unit without a value gives a missing value)."""
    cats = tr["unit_id"].cat.categories
    vals = [of_unit(u) for u in cats]
    names = sorted({v for v in vals if v is not None})
    pos = {v: i for i, v in enumerate(names)}
    code_of_cat = np.array([pos[v] if v is not None else -1 for v in vals] + [-1], dtype=np.int64)
    codes = tr["unit_id"].cat.codes.to_numpy()
    return pd.Categorical.from_codes(code_of_cat[np.where(codes < 0, len(cats), codes)], categories=names)


def part_a(z: pd.DataFrame, lk: pd.DataFrame) -> pd.DataFrame:
    rows = []
    z = z.merge(lk, on="unit_id", how="left")
    for k in (1, 2, 3):
        d = z[(z["zone"] == k) & z["ok_min_trades"] & z["t_weekly"].notna()].copy()
        m, s = d["z%d_m_t" % k].astype(float), d["z%d_s_t" % k].astype(float)
        ok = m.notna() & (s > 0) & (s < 10)                     # a spread of 10 and more comes from sets with very few weeks; such units are counted apart
        d, m, s = d[ok], m[ok], s[ok]
        dist = (d["t_weekly"].astype(float) - m) / s
        rows.append({"zone": k, "units_with_enough_trades": int(ok.size), "units_compared": int(ok.sum()), "not_compared_spread_10_or_more_or_missing": int((~ok).sum()),
                     "median_weekly_t_of_units": float(d["t_weekly"].median()), "median_of_random_mean_t": float(m.median()),
                     "share_units_above_their_random_mean": float((dist > 0).mean()), "median_distance_in_spreads": float(dist.median()),
                     "quartile_25": float(dist.quantile(0.25)), "quartile_75": float(dist.quantile(0.75)),
                     "share_2_spreads_above": float((dist >= 2).mean()), "share_2_spreads_below": float((dist <= -2).mean()),
                     "units_mean_r_positive": int(d["ok_mean_r_positive"].sum()), "units_zone_passed": int(d["zone_ok"].sum()),
                     "passes_expected_by_luck_counted": float(((d["z%d_share_pass" % k].astype(float) * d["n_sets"] + 1.0) / (d["n_sets"] + 2.0)).sum()),
                     "passes_expected_by_luck_bell": float(d["z%d_p_norm" % k].astype(float).sum())})
    return pd.DataFrame(rows)


def main():
    run_dir, list_path, list_sha = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    t0 = time.time()
    if sha(list_path) != list_sha:
        raise SystemExit("unit list does not have the given sha256")
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tabs = HERE / "tables"
    tag = "describe_%s_of_%s" % (run.run_id, run_dir.name)
    outputs, notes = [], {"described_run": run_dir.name, "counted": False, "candles_read": False, "unit_list_sha256": list_sha,
                          "trades_file_sha256": sha(run_dir / "tables" / "trades_all_units.csv.gz")}
    try:
        frame_of = {}
        for u in json.loads(list_path.read_text(encoding="utf-8"))["units"]:
            own = u["exit"]["stop"]["mode"] != "atr" or u["exit"]["target"]["mode"] != "none"
            frame_of[u["unit_id"]] = "own levels" if own else "standard stop"
        T = run_dir / "tables"
        z = pd.read_csv(T / "unit_zone_rows.csv", comment="#")
        z = z[z["zone"].astype(str).isin(["1", "2", "3"])].copy()
        z["zone"] = z["zone"].astype(int)
        for col in ("ok_mean_r_positive", "ok_min_trades", "zone_ok"):
            z[col] = z[col].astype(str).str.lower().eq("true")
        lk = pd.read_csv(T / "luck_by_unit.csv", comment="#")
        a = part_a(z, lk)
        a.to_csv(tabs / (tag + "_A_units_against_random.csv"), index=False)
        outputs.append(str(tabs / (tag + "_A_units_against_random.csv")))
        tr = read_trades(T / "trades_all_units.csv.gz")
        r = tr["r_after_commission"].astype(float)
        tr["win"] = r > 0
        tr["frame"] = by_unit_category(tr, frame_of.get)
        tr["side_name"] = np.where(tr["side"] > 0, "buy", "sell")
        b1 = tr.groupby(["zone", "side_name"]).agg(trades=("win", "size"), winners_share=("win", "mean"), mean_r=("r_after_commission", "mean")).reset_index()
        tot = tr.groupby("zone")["win"].size()
        b2 = tr.groupby(["zone", "exit_reason"]).agg(trades=("win", "size"), winners_share=("win", "mean"), mean_r=("r_after_commission", "mean")).reset_index()
        b2["share_of_zone_trades"] = b2["trades"] / b2["zone"].map(tot)
        b3 = tr.groupby(["zone", "side_name", "exit_reason"]).agg(trades=("win", "size"), mean_r=("r_after_commission", "mean")).reset_index()
        b1.to_csv(tabs / (tag + "_B_by_side.csv"), index=False)
        b2.to_csv(tabs / (tag + "_B_by_exit_reason.csv"), index=False)
        b3.to_csv(tabs / (tag + "_B_by_side_and_exit_reason.csv"), index=False)
        outputs += [str(tabs / (tag + n)) for n in ("_B_by_side.csv", "_B_by_exit_reason.csv", "_B_by_side_and_exit_reason.csv")]
        st = tr[tr["exit_reason"].isin(STOPS)].copy()
        days = (st["t_exit"] - st["t_entry"]) / 86400.0
        st["days"] = days
        c = st.groupby(["zone", "frame"]).agg(stopped_trades=("days", "size"), on_the_first_candle_after_entry=("days", lambda x: float((x == 0).mean())),
                                              within_3_days=("days", lambda x: float((x <= 3).mean())), within_7_days=("days", lambda x: float((x <= 7).mean())),
                                              median_days=("days", "median")).reset_index()
        c.to_csv(tabs / (tag + "_C_time_to_stop.csv"), index=False)
        outputs.append(str(tabs / (tag + "_C_time_to_stop.csv")))
        tr["stopped"] = tr["exit_reason"].isin(STOPS)
        d = tr.groupby(["zone", "frame"]).agg(trades=("win", "size"), winners_share=("win", "mean"), mean_r=("r_after_commission", "mean"), stopped_share=("stopped", "mean")).reset_index()
        d.to_csv(tabs / (tag + "_D_by_frame.csv"), index=False)
        outputs.append(str(tabs / (tag + "_D_by_frame.csv")))
        tr["inst"] = by_unit_category(tr, lambda u: u.split("|")[1])
        tr["large"] = r.abs() >= LARGE_R
        e1 = tr.groupby(["zone", "side_name"]).agg(trades=("win", "size"), mean_r=("r_after_commission", "mean"), median_r=("r_after_commission", "median"),
                                                 large_trades=("large", "sum")).reset_index()
        small = tr[~tr["large"]].groupby(["zone", "side_name"])["r_after_commission"].mean().rename("mean_r_without_large").reset_index()
        e1 = e1.merge(small, on=["zone", "side_name"], how="left")
        e2 = tr[tr["large"]].groupby(["zone", "inst"]).agg(large_trades=("win", "size"), units=("unit_id", "nunique"), highest_r=("r_after_commission", "max"),
                                                           lowest_r=("r_after_commission", "min"), sum_r=("r_after_commission", "sum")).reset_index()
        e1.to_csv(tabs / (tag + "_E_large_results_by_side.csv"), index=False)
        e2.to_csv(tabs / (tag + "_E_large_results_by_instrument.csv"), index=False)
        f = tr.groupby(["inst", "zone", "side_name"]).agg(trades=("win", "size"), mean_r=("r_after_commission", "mean"), median_r=("r_after_commission", "median"),
                                                          large_trades=("large", "sum")).reset_index()
        f.to_csv(tabs / (tag + "_F_by_instrument_and_side.csv"), index=False)
        outputs += [str(tabs / (tag + n)) for n in ("_E_large_results_by_side.csv", "_E_large_results_by_instrument.csv", "_F_by_instrument_and_side.csv")]
        fm = f[f["trades"] >= 1000].pivot_table(index=["inst", "side_name"], columns="zone", values="mean_r")
        fm = fm.dropna()
        all_pos = fm[(fm > 0).all(axis=1)]
        notes["wall_seconds"] = round(time.time() - t0, 1)
        notes["trades_read"] = int(len(tr))
        notes["large_r_threshold"] = LARGE_R
        footer = runlog.figure_footer(run.run_id, dh, "stored tables of %s only, zones 1 to 3; no candle read" % run_dir.name)
        txt = ["A  units against their own random comparison", a.round(4).to_string(index=False), "", "B  by side", b1.round(4).to_string(index=False), "", "B  by exit reason",
               b2.round(4).to_string(index=False), "", "B  by side and exit reason", b3.round(4).to_string(index=False), "", "C  time to stop", c.round(4).to_string(index=False), "",
               "D  by frame", d.round(4).to_string(index=False), "", "E  results of %g R and more in size, by zone and side" % LARGE_R, e1.round(4).to_string(index=False), "",
               "E  the same by zone and instrument (10 largest sums in size)", e2.reindex(e2["sum_r"].abs().sort_values(ascending=False).index).head(10).round(2).to_string(index=False), "",
               "F  instrument and side with a positive pooled mean R in all three zones (1,000 trades and more per zone and side; a description of all setups together, not a tested setup)",
               all_pos.round(4).to_string(), "", footer]
        (tabs / (tag + "_summary.txt")).write_text("\n".join(txt) + "\n", encoding="utf-8")
        outputs.append(str(tabs / (tag + "_summary.txt")))
        runlog.finish_run(run, outputs, "ok", notes=notes)
        print(run.run_id)
        print("\n".join(txt))
    except Exception:
        runlog.finish_run(run, outputs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
