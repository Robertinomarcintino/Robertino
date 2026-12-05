# -*- coding: utf-8 -*-
"""s3aw (programme addendum 14): the euro in European and in US business hours. Two logged runs, once: P3-0189 (description, not counted) and P3-0190 (W1, W2, W3 on EURUSD H1, counted).

    python research/p3_homehours/run_homehours.py

Discovery data only, through the main loader (loader rules v5), parts A / B of the forex H1 cell long:fx_major_minor (boundary of the cell by the harness rule), cost model cm-mt5-0.1.
No parameter, no option: the definitions are those of the addendum (sha256 asserted)."""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_homehours")

import datetime as dt  # noqa: E402
import gzip  # noqa: E402
import hashlib  # noqa: E402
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
from research.p3_atlas import common as C  # noqa: E402
from research.p3_homehours import homehours as HH  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search import mining as M  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402

ADDENDUM = MT5 / "library" / "00_phase3_programme_addendum14.md"
ADDENDUM_SHA = "6efdc545c91dcf164ba11ef159eadebe1b908eaaae9b0ae7dfff21f1a9712098"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
SCRIPT = "research/p3_homehours/run_homehours.py"
REGISTRY = MT5 / "reports" / "registry.csv"
REG_GZ = MT5 / "reports" / "registry_stage3aw.csv.gz"
FAMILY = "s3aw_home_hours"
TABS = HERE / "tables"
INSTR = ("EURUSD", "USDJPY", "GBPUSD")
CELL = ("H1", "long", "fx_major_minor")
WDN = ["Mon", "Tue", "Wed", "Thu", "Fri"]
EXPECTED_RUNS = ("P3-0189", "P3-0190")
RULES_TEXT = {
    "W1": "S3aw | W1 | EURUSD H1 | every weekday Monday-Friday: sell at the open of the H1 bar that starts at 05:00 London time, buy back at the open of the bar that starts at 13:00 London time | "
          "London to server time with zoneinfo (server = New York + 7 h) | no stop, no target, fixed size, one trade per day | cm-mt5-0.1 (D-035 entry test, spread of the exit bar, commission), no financing",
    "W2": "S3aw | W2 | EURUSD H1 | every weekday Monday-Friday: buy at the open of the H1 bar that starts at 13:00 London time, sell at the open of the bar that starts at 21:00 London time | "
          "London to server time with zoneinfo (server = New York + 7 h) | no stop, no target, fixed size, one trade per day | cm-mt5-0.1 (D-035 entry test, spread of the entry bar, commission), no financing",
    "W3": "S3aw | W3 | EURUSD H1 | W1 and W2 on the same day as one definition (two round trips a day; each leg skipped on its own) | London to server time with zoneinfo (server = New York + 7 h) | "
          "no stop, no target, fixed size | cm-mt5-0.1, no financing",
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_table(df, name, footer):
    p = TABS / name
    p.write_text("# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.6g"), encoding="utf-8", newline="\n")
    return str(p)


def part_of(t_entry, boundary):
    return np.where(np.asarray(t_entry) < boundary, "A", "B")


def block(g, price_change=False):
    """Statistics of a trade list (columns gross_bp, net_bp, spread_bp, comm_bp, t_entry, year)."""
    n = len(g)
    if n == 0:
        return {"n": 0}
    wk = M.week_index(g["t_entry"].to_numpy())
    tg, nw, _ = M.weekly_t_events(wk, g["gross_bp"].to_numpy())
    tn, _, _ = M.weekly_t_events(wk, g["net_bp"].to_numpy())
    by = g.groupby("year")
    ym = by["net_bp"].mean()
    yg = by["gross_bp"].mean()
    return {"n": n, "mean_gross_bp": g["gross_bp"].mean(), "mean_net_bp": g["net_bp"].mean(), "cost_roundtrip_bp": (g["spread_bp"] + g["comm_bp"]).mean(),
            "spread_bp": g["spread_bp"].mean(), "comm_bp": g["comm_bp"].mean(), "t_weekly_gross": tg, "t_weekly_net": tn, "n_weeks": nw,
            "win_rate_net": float((g["net_bp"] > 0).mean()), "n_years": int(len(ym)), "years_pos_gross": int((yg > 0).sum()), "years_pos_net": int((ym > 0).sum()),
            "share_years_pos_net": float((ym > 0).mean()), "share_years_pos_gross": float((yg > 0).mean())}


def parts_of(df):
    return [("A", df[df["part"] == "A"]), ("B", df[df["part"] == "B"]), ("all", df)]


def main():
    t0 = time.time()
    a_sha = sha(ADDENDUM)
    assert a_sha == ADDENDUM_SHA, "addendum 14 hash %s differs from the frozen one" % a_sha
    assert H.loader_rules_version() == LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    assert not REG_GZ.exists(), "%s exists already: this section runs once" % REG_GZ
    dh = dl.data_hash(C.REPO, C.EXPORT)
    TABS.mkdir(exist_ok=True)
    date = time.strftime("%Y-%m-%d", time.gmtime())
    st, _ = C.cost_tables()
    cell = [c for c in V.cell_rows(CELL[0]) if c["track"] == CELL[1] and c["group"] == CELL[2]][0]
    # --- parts A / B: boundary of the cell by the harness rule, from the bar times of the cell's instruments (as every forex H1 section)
    times = []
    for r in cell["rows"]:
        times.append(H.load_unit(r["file_name"], "H1")["time"].to_numpy(np.int64))
    boundary, share_before, how = H.cell_boundary(CELL[1], times)
    assert (boundary, how) == (1356998400, "fixed"), "cell boundary %s %s" % (boundary, how)
    units = {}
    for s in INSTR:
        row = [r for r in cell["rows"] if r["symbol"] == s][0]
        u = V.prep_unit(row, "H1", st)
        assert u.frame.attrs.get("broken_bar_rule") == "D-046"
        assert u.frame.attrs.get("period") == "discovery" and int(u.t.max()) < dl.DISCOVERY_END < dl.SEALED_FROM
        units[s] = u
    t_first = min(int(u.t[0]) for u in units.values())
    t_last = max(int(u.t[-1]) for u in units.values())
    rng_all = "%s .. %s" % (dl.epoch_text(t_first, True), dl.epoch_text(t_last, True))
    range_A = "%s .. %s" % (dl.epoch_text(int(units["EURUSD"].t[0]), True), dl.epoch_text(boundary - 1, True))
    range_B = "%s .. %s" % (dl.epoch_text(boundary, True), dl.epoch_text(int(units["EURUSD"].t[-1]), True))
    footer = lambda rid: runlog.figure_footer(rid, dh, "EURUSD H1 " + rng_all + " (discovery; part A < %s <= part B)" % dl.epoch_text(boundary, True)) + " | " + LOADER_RULES   # noqa: E731

    # ============================================================================================ P3-0189: description (not counted)
    run1 = runlog.new_run("P3", script=SCRIPT, args=[], data_hash=dh, export_name=C.EXPORT)
    assert run1.run_id == EXPECTED_RUNS[0], run1.run_id
    run1.update(study="S3aw-home-hours-description", source="real", broken_bar_rule="D-046", loader_rules=LOADER_RULES, addendum14_sha256=a_sha, counted=False)
    outs1 = []
    ft = footer(run1.run_id)
    # (a) mean H1 return by London hour, EURUSD
    u = units["EURUSD"]
    lh, ld = HH.london_hours_of(u.t)
    wd = pd.to_datetime(ld).weekday
    ret = (u.c - u.o) / u.o * HH.BP
    d = pd.DataFrame({"t": u.t, "lhour": lh, "year": pd.to_datetime(ld).year, "wd": wd, "ret_bp": ret})
    d = d[d["wd"] < 5]
    d["part"] = part_of(d["t"], boundary)
    rows = []
    for h in range(24):
        x = d[d["lhour"] == h]
        row = {"london_hour": h}
        for p, g in (("A", x[x["part"] == "A"]), ("B", x[x["part"] == "B"]), ("all", x)):
            tt, nw, _ = M.weekly_t_events(M.week_index(g["t"].to_numpy()), g["ret_bp"].to_numpy())
            row.update({"n_" + p: len(g), "mean_bp_" + p: g["ret_bp"].mean(), "t_weekly_" + p: tt})
        rows.append(row)
    outs1.append(write_table(pd.DataFrame(rows), "hh_%s_eurusd_return_by_london_hour_part.csv" % run1.run_id, ft))
    piv = d.pivot_table(index="lhour", columns="year", values="ret_bp", aggfunc="mean").reset_index().rename(columns={"lhour": "london_hour"})
    outs1.append(write_table(piv, "hh_%s_eurusd_return_by_london_hour_year.csv" % run1.run_id, ft))
    # (b) the two windows before costs, price change (up = positive), EURUSD, USDJPY, GBPUSD
    win_rows, win_year_rows = [], []
    for s in INSTR:
        un = units[s]
        days = HH.weekdays(dt.datetime.fromtimestamp(int(un.t[0]), dt.timezone.utc).date(), dt.datetime.fromtimestamp(int(un.t[-1]), dt.timezone.utc).date())
        tr, sk = HH.build_trades(un.t, un.o, un.sp, un.ok, un.comm, days, "W3", costs=False)
        tr["year"] = [x.year for x in tr["day"]]
        tr["part"] = part_of(tr["t_entry"], boundary)
        tr["gross_bp"] = tr["gross_bp"] * tr["side"]                    # price change of the window (up = +), not the sell leg's result
        tr["net_bp"] = tr["gross_bp"]
        for leg, wname in (("W1", "05:00-13:00 London"), ("W2", "13:00-21:00 London")):
            g_leg = tr[tr["leg"] == leg]
            for p, g in parts_of(g_leg):
                b = block(g)
                win_rows.append({"instrument": s, "window": wname, "part": p, "n": b["n"], "mean_change_bp": b.get("mean_gross_bp"), "t_weekly": b.get("t_weekly_gross"),
                                 "share_years_up": b.get("share_years_pos_gross"), "n_years": b.get("n_years"), "days_skipped_legs": int(((sk["leg"] == leg)).sum()) if p == "all" else ""})
            for y, g in g_leg.groupby("year"):
                win_year_rows.append({"instrument": s, "window": wname, "year": y, "n": len(g), "mean_change_bp": g["gross_bp"].mean()})
    outs1.append(write_table(pd.DataFrame(win_rows), "hh_%s_windows_before_costs.csv" % run1.run_id, ft))
    wy = pd.DataFrame(win_year_rows).pivot_table(index=["instrument", "window"], columns="year", values="mean_change_bp").reset_index()
    outs1.append(write_table(wy, "hh_%s_windows_before_costs_by_year.csv" % run1.run_id, ft))
    # (c) checks: time labelling (known dates), volume jump at the London open under the stated mapping against a fixed +1 h shift, bars per year, bars by weekday and server hour
    chk = []
    for lab, day in (("winter", dt.date(2015, 1, 14)), ("summer", dt.date(2015, 7, 15)), ("mismatch March", dt.date(2015, 3, 16)), ("mismatch late Oct", dt.date(2015, 10, 28))):
        for hh in (5, 13, 21):
            te = HH.london_to_server_epoch(day, hh)
            i = int(np.searchsorted(u.t, te))
            has = i < len(u.t) and int(u.t[i]) == te
            chk.append({"case": lab, "london_date": str(day), "london_hour": hh, "server_time": dl.epoch_text(te), "bar_exists": has, "open": float(u.o[i]) if has else np.nan,
                        "spread_points": float(u.sp[i] / st.points["EURUSD"]) if has else np.nan, "passes_D035": bool(u.ok[i]) if has else ""})
    outs1.append(write_table(pd.DataFrame(chk), "hh_%s_time_labels_known_dates.csv" % run1.run_id, ft))
    vol = u.frame["tick_volume"].to_numpy(np.float64)
    dd = pd.DataFrame({"lh": lh, "ld": pd.to_datetime(ld), "v": vol, "t": u.t})
    dd = dd[(dd["ld"].dt.weekday < 5) & (dd["t"] >= boundary)]
    dd["mm"] = [HH.dst_mismatch(x.date()) for x in dd["ld"]]
    vr = []
    for lab, m in (("mismatch weeks", dd["mm"]), ("other weeks", ~dd["mm"])):
        g = dd[m]
        prof = g.groupby("lh")["v"].mean()
        jump = prof[8] / prof[7]
        # fixed-offset alternative: hours read one hour later than the stated mapping (the error a fixed server offset would make in mismatch weeks)
        jump_alt = prof[9] / prof[8]
        vr.append({"weeks": lab, "part": "B (2013-2018)", "bars": len(g), "volume_ratio_London_08_over_07": jump, "volume_ratio_London_09_over_08": jump_alt})
    outs1.append(write_table(pd.DataFrame(vr), "hh_%s_volume_jump_at_london_open.csv" % run1.run_id, ft))
    dti = pd.to_datetime(u.t, unit="s")
    bpy = pd.DataFrame({"year": dti.year, "wd": dti.weekday, "h": dti.hour})
    outs1.append(write_table(bpy.groupby("year").size().rename("bars").reset_index(), "hh_%s_eurusd_bars_per_year.csv" % run1.run_id, ft))
    outs1.append(write_table(pd.crosstab(bpy["wd"], bpy["h"]).reset_index().rename(columns={"wd": "weekday(0=Mon)"}), "hh_%s_eurusd_bars_weekday_by_server_hour.csv" % run1.run_id, ft))
    bars_tab = pd.DataFrame([{"instrument": s, "bars_total": len(units[s].t), "bars_part_A": int((units[s].t < boundary).sum()), "bars_part_B": int((units[s].t >= boundary).sum()),
                              "first_bar": dl.epoch_text(int(units[s].t[0])), "last_bar": dl.epoch_text(int(units[s].t[-1])), "round_trip_commission_price": units[s].comm,
                              "bars_failing_D035": int((~units[s].ok).sum())} for s in INSTR])
    outs1.append(write_table(bars_tab, "hh_%s_bars_used.csv" % run1.run_id, ft))
    runlog.finish_run(run1, outs1, "ok", notes={"date_range": rng_all, "boundary_epoch": boundary, "boundary_rule": how, "share_bars_before_fixed_date": share_before, "range_A": range_A, "range_B": range_B,
                                                "wall_seconds": round(time.time() - t0, 1), "counted": False})
    print("done %s" % run1.run_id, flush=True)

    # ============================================================================================ P3-0190: the three counted definitions on EURUSD
    run2 = runlog.new_run("P3", script=SCRIPT, args=[], data_hash=dh, export_name=C.EXPORT)
    assert run2.run_id == EXPECTED_RUNS[1], run2.run_id
    run2.update(study="S3aw-home-hours-definitions", source="real", broken_bar_rule="D-046", loader_rules=LOADER_RULES, addendum14_sha256=a_sha, counted=True, n_definitions=3)
    ft = footer(run2.run_id)
    outs2 = []
    u = units["EURUSD"]
    days = HH.weekdays(dt.datetime.fromtimestamp(int(u.t[0]), dt.timezone.utc).date(), dt.datetime.fromtimestamp(int(u.t[-1]), dt.timezone.utc).date())
    allsum, allwd, ally, skipsum, skipreas, special, regrows, trades_all = [], [], [], [], [], [], [], []
    for dname in ("W1", "W2", "W3"):
        tr, sk = HH.build_trades(u.t, u.o, u.sp, u.ok, u.comm, days, dname, costs=True)
        tr["year"] = [x.year for x in tr["day"]]
        tr["part"] = part_of(tr["t_entry"], boundary)
        tr["weekday"] = [WDN[x.weekday()] for x in tr["day"]]
        tr.insert(0, "definition", dname)
        trades_all.append(tr)
        # skipped legs with their part
        he = {"W1": 5, "W2": 13}
        sk["part"] = ["A" if HH.london_to_server_epoch(r.day, he[r.leg]) < boundary else "B" for r in sk.itertuples()]
        sk["year"] = [x.year for x in sk["day"]]
        n_days = {p: sum(1 for x in days if (("A" if HH.london_to_server_epoch(x, 5) < boundary else "B") == p or p == "all")) for p in ("A", "B", "all")}
        for p, g in parts_of(tr):
            b = block(g)
            sg = sk if p == "all" else sk[sk["part"] == p]
            legs = len(DEFS_LEGS[dname])
            row = {"definition": dname, "part": p, "weekdays_in_part": n_days[p], "legs_per_day": legs, "legs_possible": n_days[p] * legs, "trades": b["n"], "legs_skipped": len(sg),
                   **{k: v for k, v in b.items() if k != "n"}}
            row["days_with_a_skipped_leg"] = int(sg["day"].nunique())
            row["days_with_both_legs_taken"] = int((g.groupby("day").size() == 2).sum()) if dname == "W3" else ""
            allsum.append(row)
            for r_, cnt in sg["reason"].value_counts().items():
                skipreas.append({"definition": dname, "part": p, "reason": r_, "legs": int(cnt)})
            for w in WDN:
                gw = g[g["weekday"] == w]
                if len(gw):
                    allwd.append({"definition": dname, "part": p, "weekday": w, "n": len(gw), "mean_gross_bp": gw["gross_bp"].mean(), "mean_net_bp": gw["net_bp"].mean(), "t_weekly_net": block(gw)["t_weekly_net"]})
        for y, g in tr.groupby("year"):
            ally.append({"definition": dname, "year": y, "part": g["part"].iloc[0] if g["part"].nunique() == 1 else "A+B", "n": len(g), "mean_gross_bp": g["gross_bp"].mean(), "mean_net_bp": g["net_bp"].mean(),
                         "cost_roundtrip_bp": (g["spread_bp"] + g["comm_bp"]).mean()})
        # break-hour and mismatch-week touches (issue I-029, DST weeks)
        for p, g in parts_of(tr):
            if not len(g):
                continue
            mm = g[g["dst_mismatch"]]
            ot = g[~g["dst_mismatch"]]
            special.append({"definition": dname, "part": p, "trades": len(g), "entry_at_server_hour_0": int((g["entry_server_hour"] == 0).sum()), "exit_at_server_hour_0": int((g["exit_server_hour"] == 0).sum()),
                            "exit_on_next_server_day": int(g["exit_next_day"].sum()), "trades_in_mismatch_weeks": len(mm), "mean_gross_mismatch_bp": mm["gross_bp"].mean() if len(mm) else np.nan,
                            "mean_net_mismatch_bp": mm["net_bp"].mean() if len(mm) else np.nan, "mean_cost_mismatch_bp": (mm["spread_bp"] + mm["comm_bp"]).mean() if len(mm) else np.nan,
                            "mean_gross_other_bp": ot["gross_bp"].mean(), "mean_net_other_bp": ot["net_bp"].mean(),
                            "entry_hours_server": ",".join(str(x) for x in sorted(g["entry_server_hour"].unique())), "exit_hours_server": ",".join(str(x) for x in sorted(g["exit_server_hour"].unique()))})
        rr = tr["net_bp"].to_numpy()
        w_, l_ = rr[rr > 0], rr[rr < 0]
        pf = float(w_.sum() / -l_.sum()) if len(l_) and w_.sum() else np.nan
        rwr = float(w_.mean() / -l_.mean()) if len(w_) and len(l_) else np.nan
        f = lambda x: "%.6g" % x if np.isfinite(x) else ""            # noqa: E731
        regrows.append({"variant_id": "HOMEHRS-%s-EURUSD-H1" % dname, "run_id": run2.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": hashlib.sha256(RULES_TEXT[dname].encode()).hexdigest(),
                        "instrument_group": "EURUSD", "timeframe": "H1", "direction": {"W1": "short", "W2": "long", "W3": "both"}[dname], "period": "discovery", "data_hash": dh[:16],
                        "cost_model": "cm-mt5-0.1", "n_trades": int(len(tr)), "win_rate": f(float((rr > 0).mean())), "profit_factor": f(pf), "reward_risk": f(rwr), "max_dd_pct": "", "ann_return_pct": "",
                        "profitable_months_pct": "", "score": "", "passes_gates": ""})
        skipsum.append(sk.assign(definition=dname))
    summ = pd.DataFrame(allsum)
    # survivor rule of s3c (stats.pass_a / pass_b), applied to bp per trade; one instrument: share positive = 1 if the mean is positive else 0 (the random benchmark is not part of addendum 14)
    for p, fn in (("A", stats.pass_a), ("B", stats.pass_b)):
        m = summ["part"] == p
        sh = np.where(summ.loc[m, "mean_net_bp"] > 0, 1.0, 0.0)
        summ.loc[m, "pass_" + p] = fn(summ.loc[m, "trades"].to_numpy(), summ.loc[m, "mean_net_bp"].to_numpy(), summ.loc[m, "t_weekly_net"].to_numpy(), sh, np.array(["H1"] * int(m.sum())))
    outs2.append(write_table(summ, "hh_%s_summary.csv" % run2.run_id, ft))
    outs2.append(write_table(pd.DataFrame(allwd), "hh_%s_by_weekday.csv" % run2.run_id, ft))
    outs2.append(write_table(pd.DataFrame(ally), "hh_%s_by_year.csv" % run2.run_id, ft))
    outs2.append(write_table(pd.DataFrame(skipreas), "hh_%s_skipped_by_reason.csv" % run2.run_id, ft))
    outs2.append(write_table(pd.concat(skipsum).assign(day=lambda x: x["day"].astype(str)), "hh_%s_skipped_legs.csv" % run2.run_id, ft))
    outs2.append(write_table(pd.DataFrame(special), "hh_%s_break_hour_and_dst_weeks.csv" % run2.run_id, ft))
    allt = pd.concat(trades_all)
    allt = allt.assign(day=allt["day"].astype(str))
    p = TABS / ("hh_%s_trades.csv.gz" % run2.run_id)
    with gzip.open(p, "wt", encoding="utf-8", newline="\n") as fh:
        fh.write("# %s\n" % ft + allt.to_csv(index=False, lineterminator="\n", float_format="%.8g"))
    outs2.append(str(p))
    # bars actually used by the trades
    used = pd.DataFrame([{"definition": d_, "part": p_, "distinct_bars_used": int(len(set(g_["i_entry"]) | set(g_["i_exit"])))} for d_, gd in allt.groupby("definition") for p_, g_ in parts_of(gd)])
    outs2.append(write_table(used, "hh_%s_bars_used_by_trades.csv" % run2.run_id, ft))
    reg = pd.DataFrame(regrows)
    reg.to_csv(REG_GZ, index=False, lineterminator="\n", compression="gzip")
    outs2.append(str(REG_GZ))
    rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
    cols = {"variant_id": "HOMEHRS-S3AW:%s" % run2.run_id, "run_id": run2.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": rules_hash, "instrument_group": "EURUSD", "timeframe": "H1",
            "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": "3"}
    header = pd.read_csv(REGISTRY, nrows=0).columns.tolist()
    line = ",".join(str(cols.get(k, "")) for k in header) + "\n"
    assert line.count(",") == 20 and "\n" not in line[:-1]
    with open(REGISTRY, "ab") as fh:
        fh.write(line.encode("utf-8"))
    runlog.finish_run(run2, outs2, "ok", notes={"date_range": rng_all, "boundary_epoch": boundary, "boundary_rule": how, "range_A": range_A, "range_B": range_B, "n_definitions_counted": 3,
                                                "wall_seconds": round(time.time() - t0, 1), "registry_detail": str(REG_GZ), "description_run": run1.run_id})
    print("done %s" % run2.run_id, flush=True)


DEFS_LEGS = HH.DEFS

if __name__ == "__main__":
    main()
