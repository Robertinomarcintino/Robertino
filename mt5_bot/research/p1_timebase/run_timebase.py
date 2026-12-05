# -*- coding: utf-8 -*-
"""P1-TB01: which clock do the forex H1 bar stamps follow? Tick volume and bar times only; no returns, no prices, no rule.

    python research/p1_timebase/run_timebase.py

Discovery data only, through the main loader (loader rules v5), as run_homehours.py loads it: EURUSD, GBPUSD, USDJPY H1 of the forex cell long:fx_major_minor.
Run folder runs/P1-TB01 (fixed ID; refuses to run twice)."""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_timebase")

import datetime as dt  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p1_timebase import timebase as TB  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402

RUN_ID = "P1-TB01"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
SCRIPT = "research/p1_timebase/run_timebase.py"
TABS = HERE / "tables"
INSTR = ("EURUSD", "GBPUSD", "USDJPY")
CELL = ("H1", "long", "fx_major_minor")


def write_table(df, name, footer):
    p = TABS / name
    p.write_text("# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.6g"), encoding="utf-8", newline="\n")
    return str(p)


def main():
    t0 = time.time()
    assert H.loader_rules_version() == LOADER_RULES, H.loader_rules_version()
    runs_root = runlog.default_runs_root()
    assert not (runs_root / RUN_ID).exists(), "%s exists already" % RUN_ID
    dh = dl.data_hash(C.REPO, C.EXPORT)
    cell = [c for c in V.cell_rows(CELL[0]) if c["track"] == CELL[1] and c["group"] == CELL[2]][0]
    cals, profs, shown, relframes = {}, [], [], []
    for s in INSTR:
        row = [r for r in cell["rows"] if r["symbol"] == s][0]
        u = H.load_unit(row["file_name"], "H1")
        assert u.attrs.get("broken_bar_rule") == "D-046" and u.attrs.get("period") == "discovery"
        t = u["time"].to_numpy(np.int64)
        assert int(t.max()) < dl.DISCOVERY_END < dl.SEALED_FROM
        vol = u["tick_volume"].to_numpy(np.float64)
        cal = TB.calendar(t)
        cals[s] = cal
        cal2 = cal.copy()
        cal2["rel"] = vol / pd.Series(vol).groupby(cal["year"].to_numpy()).transform("mean").to_numpy()
        relframes.append(cal2)
        p = TB.profile_table(cal, vol)
        p.insert(0, "instrument", s)
        profs.append(p)
        shown.append({"instrument": s, "bars": len(t), "first_bar": dl.epoch_text(int(t[0])), "last_bar": dl.epoch_text(int(t[-1])), "bars_tick_volume_zero_or_missing": int((~(vol > 0)).sum())})
    t_first, t_last = min(c["t"].min() for c in cals.values()), max(c["t"].max() for c in cals.values())
    rng = "%s .. %s" % (dl.epoch_text(int(t_first), True), dl.epoch_text(int(t_last), True))
    run = runlog.Run({"run_id": RUN_ID, "started_utc": runlog.now_utc(), "script": SCRIPT, "arguments": [], "data_hash": dh, "export_name": C.EXPORT, "cost_model": dl.COST_MODEL,
                      "git_commit": runlog._git_commit(), "status": "running", "outputs": []})
    (runs_root / RUN_ID).mkdir(parents=True)
    run["dir"] = str(runs_root / RUN_ID)
    run.update(study="P1-timebase-tick-volume-clock", source="real", broken_bar_rule="D-046", loader_rules=LOADER_RULES, counted=False,
               measurement_only="tick volume and bar times; no price, no return, no rule")
    runlog._write(run)
    ft = runlog.figure_footer(RUN_ID, dh, "%s H1 %s (discovery, loader cut-off %s)" % ("+".join(INSTR), rng, dl.epoch_text(dl.DISCOVERY_END, True))) + " | " + LOADER_RULES
    outs = [write_table(pd.DataFrame(shown), "tb_%s_bars_used.csv" % RUN_ID, ft)]

    prof = pd.concat(profs, ignore_index=True)
    allp = prof.copy()
    allp["instrument"] = "ALL3"
    prof_all = pd.concat([prof, allp], ignore_index=True)

    # ---- 1/2: profiles and steps, per year and per block (pooled instruments: ALL3 = relative volume pooled over the three instruments)
    def step_rows(level):
        rows = []
        keys = ["instrument", level, "kind"]
        for (ins, per, kind), g in prof_all.groupby(keys):
            pr = TB.pool(g, ["hour"])
            sh = TB.share_vector(pr["hour"].to_numpy(), pr["sum_rel"].to_numpy(), pr["n_bars"].to_numpy())
            nb = pr.set_index("hour")["n_bars"].reindex(range(24)).fillna(0)
            st = TB.steps(sh)
            row = {"instrument": ins, level: per, "kind": kind, "bars": int(nb.sum()), "min_bars_in_an_hour": int(nb.min())}
            if ins == "ALL3":
                pass
            for k in ("lon_hour", "us_hour", "lon_second_hour", "us_second_hour", "lon_ratio_hour", "us_ratio_hour"):
                row[k] = st[k]
            for k in ("lon_rise", "lon_second_rise", "lon_ratio", "us_rise", "us_second_rise", "us_ratio"):
                row[k] = st[k]
            rows.append(row)
        return pd.DataFrame(rows)

    # weeks per cell (distinct weeks with bars Mon-Fri)
    wk = []
    for s, cal in cals.items():
        w = cal[cal["wd"] < 5].groupby(["year", "block", "kind"])["week"].nunique().reset_index(name="weeks")
        w["instrument"] = s
        wk.append(w)
    wk = pd.concat(wk)
    wk_all = wk.groupby(["year", "block", "kind"], as_index=False)["weeks"].max().assign(instrument="ALL3")   # same calendar weeks for the three instruments (max = weeks with bars)
    wk = pd.concat([wk, wk_all])
    sy = step_rows("year")
    sy = sy.merge(wk[["instrument", "year", "kind", "weeks"]], on=["instrument", "year", "kind"], how="left")
    sb = step_rows("block")
    wb = wk.groupby(["instrument", "block", "kind"], as_index=False)["weeks"].sum()
    sb = sb.merge(wb, on=["instrument", "block", "kind"], how="left")
    outs.append(write_table(sy, "tb_%s_steps_by_year_kind.csv" % RUN_ID, ft))
    outs.append(write_table(sb, "tb_%s_steps_by_block_kind.csv" % RUN_ID, ft))

    def prof_long(level):
        rows = []
        for (ins, per, kind), g in prof_all.groupby(["instrument", level, "kind"]):
            pr = TB.pool(g, ["hour"])
            sh = TB.share_vector(pr["hour"].to_numpy(), pr["sum_rel"].to_numpy(), pr["n_bars"].to_numpy())
            nb = pr.set_index("hour")["n_bars"].reindex(range(24)).fillna(0)
            for h in range(24):
                rows.append({"instrument": ins, level: per, "kind": kind, "server_hour": h, "share_of_day": sh[h], "n_bars": int(nb[h])})
        return pd.DataFrame(rows)
    outs.append(write_table(prof_long("year"), "tb_%s_profile_by_year_kind.csv" % RUN_ID, ft))
    outs.append(write_table(prof_long("block"), "tb_%s_profile_by_block_kind.csv" % RUN_ID, ft))

    # ---- expected server hours of London 08:00 and NY 08:30 / 09:30 under the two readings, by block and kind (representative = every week of the kind, must be constant)
    exp_rows = []
    weeks_all = sorted(set(cals["EURUSD"]["week"]))
    tmp = []
    for m in weeks_all:
        d = dt.date(1970, 1, 1) + dt.timedelta(days=int(m))
        e = TB.expected_server_hours(d)
        tmp.append({"block": TB.block_of(d.year), "kind": TB.week_kind(d), **e})
    tmp = pd.DataFrame(tmp)
    for (b, k), g in tmp.groupby(["block", "kind"]):
        row = {"block": b, "kind": k, "weeks": len(g)}
        for col in [c for c in g.columns if c not in ("block", "kind")]:
            vc = g[col].value_counts()
            row[col] = int(vc.index[0])
            if len(vc) > 1:
                row[col + "_other"] = ";".join("%d(%d)" % (i, n) for i, n in vc.items())
        exp_rows.append(row)
    outs.append(write_table(pd.DataFrame(exp_rows), "tb_%s_expected_server_hours.csv" % RUN_ID, ft))

    # ---- 3: week edges
    er, fl = [], []
    for s, cal in cals.items():
        w = TB.week_edges(cal)
        w["instrument"] = s
        er.append(w)
    ew = pd.concat(er, ignore_index=True)
    ew2 = ew.copy()
    ew2["instrument"] = "ALL3"
    ewa = pd.concat([ew, ew2], ignore_index=True)

    def edge_tab(level):
        g = ewa.groupby(["instrument", level, "kind"]).agg(weeks=("mon00", "size"), mon_0000=("mon00", "sum"), mon_0100=("mon01", "sum"), fri_2300=("fri23", "sum"), sat_0000=("sat00", "sum")).reset_index()
        return g
    outs.append(write_table(edge_tab("year"), "tb_%s_week_edges_by_year_kind.csv" % RUN_ID, ft))
    outs.append(write_table(edge_tab("block"), "tb_%s_week_edges_by_block_kind.csv" % RUN_ID, ft))
    ewa["first_bar"] = ["%s %02d:00" % (["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][a], b) for a, b in zip(ewa["first_wd"], ewa["first_hour"])]
    ewa["last_bar"] = ["%s %02d:00" % (["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][a], b) for a, b in zip(ewa["last_wd"], ewa["last_hour"])]
    ft_ = ewa.groupby(["instrument", "block", "kind", "first_bar"]).size().reset_index(name="weeks")
    lt_ = ewa.groupby(["instrument", "block", "kind", "last_bar"]).size().reset_index(name="weeks")
    outs.append(write_table(ft_, "tb_%s_first_bar_of_week.csv" % RUN_ID, ft))
    outs.append(write_table(lt_, "tb_%s_last_bar_of_week.csv" % RUN_ID, ft))
    # which weeks have Monday 00:00 (EURUSD): by year and kind is in the edge table; list of week Mondays for the check
    m0 = ew[(ew["instrument"] == "EURUSD") & ew["mon00"]][["week", "year", "kind"]].copy()
    m0["monday"] = [str(dt.date(1970, 1, 1) + dt.timedelta(days=int(x))) for x in m0["week"]]
    outs.append(write_table(m0[["monday", "year", "kind"]], "tb_%s_eurusd_weeks_with_monday_0000.csv" % RUN_ID, ft))

    # ---- week-by-week shift of the tick-volume profile against the 2008-2012 normal-week profile (relative clock)
    WP = TB.week_profiles(relframes)
    hc = list(range(24))
    A = WP[hc].to_numpy()
    kind, yr = WP["kind"].to_numpy(), WP["year"].to_numpy()
    ref = {k: np.nanmean(A[(kind == k) & (yr >= 2008) & (yr <= 2012)], axis=0) for k in ("a_winter", "b_summer")}
    mons = [dt.date(1970, 1, 1) + dt.timedelta(days=int(w)) for w in WP.index]
    rows = []
    for i, w in enumerate(WP.index):
        sw, cw, _ = TB.best_shift(A[i], ref["a_winter"])
        ss, cs, _ = TB.best_shift(A[i], ref["b_summer"])
        norm = kind[i] in ("a_winter", "b_summer")
        rows.append({"week": int(w), "monday": str(mons[i]), "kind": kind[i], "year": int(yr[i]), "block": WP["block"].iloc[i], "bars_tue_thu_3_instruments": int(WP["bars"].iloc[i]),
                     "shift_vs_winter_ref": sw, "corr_vs_winter_ref": cw, "shift_vs_summer_ref": ss, "corr_vs_summer_ref": cs,
                     "shift_vs_own_season_ref": (sw if kind[i] == "a_winter" else ss) if norm else np.nan,
                     "shift_vs_other_season_ref": (ss if kind[i] == "a_winter" else sw) if norm else np.nan})
    WK = pd.DataFrame(rows)
    outs.append(write_table(WK, "tb_%s_week_shift.csv" % RUN_ID, ft))
    NW = WK[WK["kind"].isin(["a_winter", "b_summer"])].copy()
    outs.append(write_table(TB.segments(NW, "shift_vs_own_season_ref"), "tb_%s_shift_segments_normal_weeks.csv" % RUN_ID, ft))
    outs.append(write_table(NW.groupby(["block", "kind", "shift_vs_own_season_ref"]).size().reset_index(name="weeks"), "tb_%s_shift_own_season_by_block.csv" % RUN_ID, ft))
    outs.append(write_table(NW.groupby(["block", "kind", "shift_vs_other_season_ref"]).size().reset_index(name="weeks"), "tb_%s_shift_other_season_by_block.csv" % RUN_ID, ft))
    outs.append(write_table(NW.groupby(["year", "kind", "shift_vs_own_season_ref"]).size().reset_index(name="weeks"), "tb_%s_shift_own_season_by_year.csv" % RUN_ID, ft))
    # mismatch weeks: shift of the London window (hours 6..13) and of the US window (hours 12..20) against the mean profile of the normal weeks within +-8 weeks
    mm = []
    idx_norm = np.array([k in ("a_winter", "b_summer") for k in kind])
    wk_arr = WP.index.to_numpy()
    for i in range(len(WP)):
        if kind[i] in ("c_spring", "d_autumn"):
            near = idx_norm & (np.abs(wk_arr - wk_arr[i]) <= 8 * 7)
            if near.sum() < 4:
                continue
            r_ = np.nanmean(A[near], axis=0)
            sl, cl, _ = TB.best_shift(A[i], r_, 6, 13)
            su, cu, _ = TB.best_shift(A[i], r_, 12, 20)
            mm.append({"monday": str(mons[i]), "kind": kind[i], "year": int(yr[i]), "block": WP["block"].iloc[i], "neighbour_normal_weeks": int(near.sum()),
                       "shift_london_window_6_13": sl, "corr_london": cl, "shift_us_window_12_20": su, "corr_us": cu})
    MM = pd.DataFrame(mm)
    outs.append(write_table(MM, "tb_%s_mismatch_week_window_shifts.csv" % RUN_ID, ft))
    srows = []
    for (b, k), g in MM.groupby(["block", "kind"]):
        c3 = lambda col: "%d/%d/%d" % tuple(int((g[col] == v).sum()) for v in (-1, 0, 1))   # noqa: E731
        srows.append({"block": b, "kind": k, "weeks": len(g), "london_window_shift_counts(-1/0/+1)": c3("shift_london_window_6_13"), "us_window_shift_counts(-1/0/+1)": c3("shift_us_window_12_20"),
                      "london_other": int((~g["shift_london_window_6_13"].isin([-1, 0, 1])).sum()), "us_other": int((~g["shift_us_window_12_20"].isin([-1, 0, 1])).sum())})
    outs.append(write_table(pd.DataFrame(srows), "tb_%s_mismatch_window_shift_summary.csv" % RUN_ID, ft))

    runlog.finish_run(run, outs, "ok", notes={"date_range": rng, "instruments": list(INSTR), "wall_seconds": round(time.time() - t0, 1), "unit": "server hour as stamped; week = Monday-based, kind from zoneinfo at Wednesday noon; year = year of the Monday"})
    print("done", RUN_ID, round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
