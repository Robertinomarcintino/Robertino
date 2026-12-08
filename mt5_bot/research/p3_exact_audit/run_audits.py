# -*- coding: utf-8 -*-
"""Logic audit of a finished run of the exact-indicator track, as one logged run (run log O-204 / O-205). Nothing is counted toward N: no setup is tested, the stored trades of the audited
run are checked. Three parts:
  1. audit_part1_candles.py   every stored zone-1 trade against the candles (17 checks), plain numpy
  2. audit_part2_resim.py     every unit simulated once more on the zone-1 candles by a plain Python loop written from the frozen addendum, trades compared one for one
  3. here                     trade count, mean R, weekly t and the pass rule of every unit and zone (zones 1 to 3) recomputed with pandas from the stored trades and compared with the run's table
Parts 1 and 2 read zone-1 candles only (the marker of the audited list is spent); part 3 reads no candles.
Usage: python -m research.p3_exact_audit.run_audits <audited run dir> <units.json> <list sha256>"""
import hashlib
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import runlog            # noqa: E402
from research.p3_exact import data as DATA     # noqa: E402
from research.p3_exact_audit.lean_trades import read_trades_lean, small_int  # noqa: E402

SCRIPT = "research/p3_exact_audit/run_audits.py"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _unit_zone_stats(tr: pd.DataFrame) -> pd.DataFrame:
    """Per unit and zone: trade count, mean R, weeks counted, weekly mean and spread, weekly t. `tr`: unit_id, zone, week (any integer for the week), r_after_commission, in file order."""
    ws = tr.groupby(["unit_id", "zone", "week"], sort=False)["r_after_commission"].sum()
    g = ws.groupby(level=[0, 1])
    wk = pd.DataFrame({"n_weeks_a": g.size(), "w_mean": g.mean(), "w_sd": g.std(ddof=1)})
    wk["t_a"] = wk["w_mean"] / (wk["w_sd"] / np.sqrt(wk["n_weeks_a"]))
    wk.loc[(wk["n_weeks_a"] < 10) | ~(wk["w_sd"] > 0), "t_a"] = np.nan
    b = tr.groupby(["unit_id", "zone"], sort=False)["r_after_commission"].agg(n_a="size", mean_a="mean")
    return b.join(wk).reset_index()


def _week_frame(ch: pd.DataFrame) -> pd.DataFrame:
    """The four columns used, the week of the entry (weeks Monday to Sunday) as its integer ordinal: the same grouping as the period itself, and the weeks since 1970 fit in four bytes."""
    wk = pd.to_datetime(ch["t_entry"], unit="s").dt.to_period("W-SUN")
    return pd.DataFrame({"unit_id": ch["unit_id"], "zone": small_int(ch["zone"]), "r_after_commission": ch["r_after_commission"], "week": wk.array.asi8.astype("int32")})


class _NotContiguous(Exception):
    pass


def _stats_by_unit_blocks(path: Path, chunk: int = 2_000_000) -> pd.DataFrame:
    """The statistics of every unit and zone, computed block by block over the units of the file (I-067): the runner writes the trades of one unit together, so a block of complete units gives the same
    groups, in the same row order, as the whole file would, and every sum, mean and spread is the same number. Raises _NotContiguous if the rows of a unit are not together."""
    parts, finished, pending = [], set(), None
    for ch in pd.read_csv(path, comment="#", usecols=["unit_id", "t_entry", "zone", "r_after_commission"], chunksize=chunk):
        ch = _week_frame(ch[ch["zone"].isin([1, 2, 3])])
        if pending is not None:
            ch, pending = pd.concat([pending, ch], ignore_index=True), None
        if ch.empty:
            continue
        u = ch["unit_id"].to_numpy()
        starts = np.flatnonzero(np.concatenate([[True], u[1:] != u[:-1]]))
        if len(starts) != len(set(u[starts])) or finished.intersection(u[starts]):
            raise _NotContiguous
        cut = int(starts[-1])                                        # the last unit may go on in the next chunk: keep it back
        pending = ch.iloc[cut:]
        if cut:
            finished.update(u[starts[:-1]])
            parts.append(_unit_zone_stats(ch.iloc[:cut]))
    if pending is not None:
        if finished.intersection(pending["unit_id"].unique()):
            raise _NotContiguous
        parts.append(_unit_zone_stats(pending))
    return pd.concat(parts, ignore_index=True)


def part3(run_dir: Path, out: Path) -> dict:
    # zones 1 to 3 only (the rows of other zones never reach the comparison table), the four columns used, read in chunks (I-067)
    path = run_dir / "tables" / "trades_all_units.csv.gz"
    try:
        a = _stats_by_unit_blocks(path)
    except _NotContiguous:                                           # rows of a unit not together: the whole file at once, the unit ids as categories with sorted categories (codes: groups in order of first appearance)
        tr = read_trades_lean(path, ["unit_id", "t_entry", "zone", "r_after_commission"], zones=(1, 2, 3), cat_cols=("unit_id",), prep=_week_frame)
        cats = tr["unit_id"].cat.categories
        tr["unit_id"] = tr["unit_id"].cat.codes.to_numpy()
        a = _unit_zone_stats(tr)
        a["unit_id"] = pd.Series(cats[a["unit_id"].to_numpy()])
    z = pd.read_csv(run_dir / "tables" / "unit_zone_rows.csv", comment="#")
    z = z[z["zone"].astype(str).isin(["1", "2", "3"])].copy()
    z["zone"] = z["zone"].astype(int)
    m = z.merge(a, on=["unit_id", "zone"], how="left")
    m["n_a"] = m["n_a"].fillna(0).astype(int)
    need = m["min_trades"].astype(int)
    res = {"unit_zones": int(len(m)), "unit_zones_with_trades": int((m["n_a"] > 0).sum()), "trade_count_differs": int((m["n_a"] != m["n_trades"].astype(int)).sum())}
    w = m[m["n_a"] > 0]
    res["mean_r_largest_abs_difference"] = float((w["mean_a"] - w["mean_r"].astype(float)).abs().max())
    both = w[w["t_a"].notna() & w["t_weekly"].notna()]
    res["weekly_t_compared"] = int(len(both))
    res["weeks_counted_differ"] = int((both["n_weeks_a"] != both["n_weeks"].astype(int)).sum())
    d = (both["t_a"] - both["t_weekly"].astype(float)).abs()
    res["weekly_t_differs_by_more_than_1e-4"] = int((d > 1e-4).sum())
    res["of_them_with_abs_t_below_10"] = int(((d > 1e-4) & (both["t_weekly"].astype(float).abs() < 10)).sum())
    res["weekly_t_defined_on_one_side_only"] = int((w["t_a"].notna() != w["t_weekly"].notna()).sum())
    ok_a = (m["mean_a"] > 0) & (m["n_a"] >= need) & (m["t_a"] >= 2.0)
    ok_r = m["zone_ok"].astype(str).str.lower().eq("true")
    res["zone_pass_flag_differs"] = int((ok_a.to_numpy() != ok_r.to_numpy()).sum())
    res["zone_passes_recomputed_z1_z2_z3"] = [int(ok_a[m["zone"] == k].sum()) for k in (1, 2, 3)]
    cls = ok_a.groupby(m["unit_id"]).sum()
    n_zone = m.groupby("unit_id")["zone"].nunique()
    res["units"] = int(len(cls))
    res["units_classified_recomputed"] = int(((cls == 3) & (n_zone == 3)).sum())
    pd.DataFrame([{"item": k, "value": v} for k, v in res.items()]).to_csv(out, index=False)
    return res


def main():
    run_dir, list_path, list_sha = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    t0 = time.time()
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tabs = HERE / "tables"
    tabs.mkdir(exist_ok=True)
    tag = "audit_%s_of_%s" % (run.run_id, run_dir.name)
    outputs, notes = [], {"audited_run": run_dir.name, "counted": False, "trades_file_sha256": sha(run_dir / "tables" / "trades_all_units.csv.gz"), "unit_list_sha256": list_sha}
    try:
        p1 = tabs / (tag + "_part1_checks.csv")
        r1 = subprocess.run([sys.executable, str(HERE / "audit_part1_candles.py"), str(run_dir), str(list_path), str(p1)], capture_output=True, text=True)
        if r1.returncode:
            raise RuntimeError("part 1 failed: " + r1.stderr[-2000:])
        d1 = pd.read_csv(p1)
        notes["part1_checks"] = int(len(d1))
        notes["part1_trades_checked_largest_check"] = int(d1["trades_checked"].max())
        notes["part1_not_as_expected_total"] = int(d1["not_as_expected"].sum())
        outputs.append(str(p1))
        d2dir = tabs / (tag + "_part2")
        r2 = subprocess.run([sys.executable, str(HERE / "audit_part2_resim.py"), str(run_dir), str(list_path), list_sha, str(d2dir)], capture_output=True, text=True)
        if r2.returncode:
            raise RuntimeError("part 2 failed: " + r2.stderr[-2000:])
        d2 = pd.read_csv(d2dir / ("audit2_%s_zone1_resimulation.csv" % run_dir.name))
        for _, r in d2.iterrows():
            notes["part2 | %s | %s" % (r["part"], r["item"])] = int(r["count"])
        outputs += [str(p) for p in sorted(d2dir.iterdir())]
        p3 = tabs / (tag + "_part3_statistics.csv")
        for k, v in part3(run_dir, p3).items():
            notes["part3 | " + k] = v
        outputs.append(str(p3))
        notes["wall_seconds"] = round(time.time() - t0, 1)
        footer = runlog.figure_footer(run.run_id, dh, "zone-1 candles only (parts 1, 2); stored trades of zones 1 to 3 (part 3)")
        (tabs / (tag + "_summary.txt")).write_text("\n".join("%s: %s" % kv for kv in notes.items()) + "\n" + footer + "\n", encoding="utf-8")
        outputs.append(str(tabs / (tag + "_summary.txt")))
        runlog.finish_run(run, outputs, "ok", notes=notes)
        print(run.run_id)
        for kv in notes.items():
            print("%s: %s" % kv)
    except Exception:
        runlog.finish_run(run, outputs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
