# -*- coding: utf-8 -*-
"""s3ay (programme addendum 16): the euro in European and US business hours on the MEASURED bar clock. One logged run, P3-0192: W1c, W2c, W3c on EURUSD H1 (counted, 3) plus description (not counted).

    python research/p3_homehours/run_homehours_c.py

Same data, cell, parts A / B, cost code, statistics and survivor test as run_homehours.py (s3aw, P3-0190); only the mapping London hour -> server bar is the one of addendum 16 (homehours.london_to_server_epoch_c).
Discovery data only through the main loader. No parameter, no option; refuses to run when runs/P3-0192 or the registry detail file exists."""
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
from research.p3_homehours import run_homehours as R14  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search import mining as M  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402

ADDENDUM16 = MT5 / "library" / "00_phase3_programme_addendum16.md"
ADDENDUM16_SHA = "509eb8a470fd517d0687229ea6c9200597cadb155ce847a67c2e848528ca492c"
SCRIPT = "research/p3_homehours/run_homehours_c.py"
REGISTRY = MT5 / "reports" / "registry.csv"
REG_GZ = MT5 / "reports" / "registry_stage3ay.csv.gz"
FAMILY = "s3ay_home_hours_clock"
EXPECTED_RUN = "P3-0192"
OLD_RUN = "P3-0190"
TABS = HERE / "tables"
CELL = R14.CELL
WDN = R14.WDN
LEG_HOURS = {"W1": 5, "W2": 13}
RULES_TEXT = {
    "W1c": "S3ay | W1c | EURUSD H1 | every weekday Monday-Friday: sell at the open of the H1 bar that starts at 05:00 London time, buy back at the open of the bar that starts at 13:00 London time | "
           "London to server time on the measured clock of addendum 16 (server hour = London hour + K by week of the Monday; K 2 / 3 stretches; New York + 7 h from 2018-02-26; weeks of 2017-03-13, 2017-03-20, 2017-10-30 skipped) | "
           "no stop, no target, fixed size, one trade per day | cm-mt5-0.1 (D-035 entry test, spread of the exit bar, commission), no financing",
    "W2c": "S3ay | W2c | EURUSD H1 | every weekday Monday-Friday: buy at the open of the H1 bar that starts at 13:00 London time, sell at the open of the bar that starts at 21:00 London time | "
           "London to server time on the measured clock of addendum 16 (server hour = London hour + K by week of the Monday; K 2 / 3 stretches; New York + 7 h from 2018-02-26; weeks of 2017-03-13, 2017-03-20, 2017-10-30 skipped) | "
           "no stop, no target, fixed size, one trade per day | cm-mt5-0.1 (D-035 entry test, spread of the entry bar, commission), no financing",
    "W3c": "S3ay | W3c | EURUSD H1 | W1c and W2c on the same day as one definition (two round trips a day; each leg skipped on its own) | London to server time on the measured clock of addendum 16 | "
           "no stop, no target, fixed size | cm-mt5-0.1, no financing",
}
BASE = {"W1c": "W1", "W2c": "W2", "W3c": "W3"}


def main():
    t0 = time.time()
    assert R14.sha(ADDENDUM16) == ADDENDUM16_SHA, "addendum 16 hash differs from the frozen one"
    assert R14.sha(R14.ADDENDUM) == R14.ADDENDUM_SHA, "addendum 14 hash differs from the frozen one"
    assert H.loader_rules_version() == R14.LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    assert not (runlog.default_runs_root() / EXPECTED_RUN).exists(), "runs/%s exists already: this section runs once" % EXPECTED_RUN
    assert not REG_GZ.exists(), "%s exists already: this section runs once" % REG_GZ
    dh = dl.data_hash(C.REPO, C.EXPORT)
    TABS.mkdir(exist_ok=True)
    date = time.strftime("%Y-%m-%d", time.gmtime())
    st, _ = C.cost_tables()
    cell = [c for c in V.cell_rows(CELL[0]) if c["track"] == CELL[1] and c["group"] == CELL[2]][0]
    times = [H.load_unit(r["file_name"], "H1")["time"].to_numpy(np.int64) for r in cell["rows"]]
    boundary, share_before, how = H.cell_boundary(CELL[1], times)
    assert (boundary, how) == (1356998400, "fixed"), "cell boundary %s %s" % (boundary, how)
    row = [r for r in cell["rows"] if r["symbol"] == "EURUSD"][0]
    u = V.prep_unit(row, "H1", st)
    assert u.frame.attrs.get("broken_bar_rule") == "D-046"
    assert u.frame.attrs.get("period") == "discovery" and int(u.t.max()) < dl.DISCOVERY_END < dl.SEALED_FROM
    rng_all = "%s .. %s" % (dl.epoch_text(int(u.t[0]), True), dl.epoch_text(int(u.t[-1]), True))
    range_A = "%s .. %s" % (dl.epoch_text(int(u.t[0]), True), dl.epoch_text(boundary - 1, True))
    range_B = "%s .. %s" % (dl.epoch_text(boundary, True), dl.epoch_text(int(u.t[-1]), True))
    run = runlog.new_run("P3", script=SCRIPT, args=[], data_hash=dh, export_name=C.EXPORT)
    assert run.run_id == EXPECTED_RUN, run.run_id
    run.update(study="S3ay-home-hours-measured-clock", source="real", broken_bar_rule="D-046", loader_rules=R14.LOADER_RULES, addendum16_sha256=ADDENDUM16_SHA,
               addendum14_sha256=R14.ADDENDUM_SHA, counted=True, n_definitions=3)
    ft = runlog.figure_footer(run.run_id, dh, "EURUSD H1 " + rng_all + " (discovery; part A < %s <= part B)" % dl.epoch_text(boundary, True)) + " | " + R14.LOADER_RULES
    outs = []
    wt = lambda df, name: outs.append(R14.write_table(df, "hh_%s_%s" % (run.run_id, name), ft))      # noqa: E731
    R14.TABS = TABS

    days = HH.weekdays(dt.datetime.fromtimestamp(int(u.t[0]), dt.timezone.utc).date(), dt.datetime.fromtimestamp(int(u.t[-1]), dt.timezone.utc).date())
    he_old = lambda day, leg: HH.london_to_server_epoch(day, LEG_HOURS[leg])      # noqa: E731
    part_of_day = lambda day: "A" if HH.london_to_server_epoch(day, 5) < boundary else "B"       # noqa: E731
    n_days = {p: sum(1 for x in days if part_of_day(x) == p or p == "all") for p in ("A", "B", "all")}

    allsum, allwd, ally, skipsum, skipreas, chg_rows, regrows, trades_all = [], [], [], [], [], [], [], []
    for cname in ("W1c", "W2c", "W3c"):
        dname = BASE[cname]
        tr, sk = HH.build_trades(u.t, u.o, u.sp, u.ok, u.comm, days, dname, costs=True, mapper=HH.london_to_server_epoch_c)
        tr["year"] = [x.year for x in tr["day"]]
        tr["part"] = R14.part_of(tr["t_entry"], boundary)
        tr["weekday"] = [WDN[x.weekday()] for x in tr["day"]]
        # does the measured clock move this trade's bars against the s3aw mapping?
        old_e = np.array([HH.london_to_server_epoch(d_, LEG_HOURS[l_]) for d_, l_ in zip(tr["day"], tr["leg"])], np.int64)
        old_x = np.array([HH.london_to_server_epoch(d_, {"W1": 13, "W2": 21}[l_]) for d_, l_ in zip(tr["day"], tr["leg"])], np.int64)
        tr["clock_changed"] = (tr["t_entry"].to_numpy() != old_e) | (tr["t_exit"].to_numpy() != old_x)
        tr.insert(0, "definition", cname)
        trades_all.append(tr)
        sk["part"] = [part_of_day(r.day) for r in sk.itertuples()]
        sk["year"] = [x.year for x in sk["day"]]
        for p, g in R14.parts_of(tr):
            b = R14.block(g)
            sg = sk if p == "all" else sk[sk["part"] == p]
            legs = len(HH.DEFS[dname])
            r_ = {"definition": cname, "part": p, "weekdays_in_part": n_days[p], "legs_per_day": legs, "legs_possible": n_days[p] * legs, "trades": b["n"], "legs_skipped": len(sg),
                  **{k: v for k, v in b.items() if k != "n"}}
            r_["days_with_a_skipped_leg"] = int(sg["day"].nunique())
            r_["days_with_both_legs_taken"] = int((g.groupby("day").size() == 2).sum()) if dname == "W3" else ""
            allsum.append(r_)
            for r2, cnt in sg["reason"].value_counts().items():
                skipreas.append({"definition": cname, "part": p, "reason": r2, "legs": int(cnt)})
            for w in WDN:
                gw = g[g["weekday"] == w]
                if len(gw):
                    allwd.append({"definition": cname, "part": p, "weekday": w, "n": len(gw), "mean_gross_bp": gw["gross_bp"].mean(), "mean_net_bp": gw["net_bp"].mean(), "t_weekly_net": R14.block(gw)["t_weekly_net"]})
            for lab, gg in (("clock changed against s3aw", g[g["clock_changed"]]), ("clock the same as s3aw", g[~g["clock_changed"]])):
                chg_rows.append({"definition": cname, "part": p, "weeks": lab, "trades": len(gg), "mean_gross_bp": gg["gross_bp"].mean() if len(gg) else np.nan, "mean_net_bp": gg["net_bp"].mean() if len(gg) else np.nan,
                                 "t_weekly_net": R14.block(gg).get("t_weekly_net", np.nan) if len(gg) else np.nan})
        for y, g in tr.groupby("year"):
            ally.append({"definition": cname, "year": y, "part": g["part"].iloc[0] if g["part"].nunique() == 1 else "A+B", "n": len(g), "mean_gross_bp": g["gross_bp"].mean(), "mean_net_bp": g["net_bp"].mean(),
                         "cost_roundtrip_bp": (g["spread_bp"] + g["comm_bp"]).mean()})
        rr = tr["net_bp"].to_numpy()
        w_, l_ = rr[rr > 0], rr[rr < 0]
        pf = float(w_.sum() / -l_.sum()) if len(l_) and w_.sum() else np.nan
        rwr = float(w_.mean() / -l_.mean()) if len(w_) and len(l_) else np.nan
        f = lambda x: "%.6g" % x if np.isfinite(x) else ""            # noqa: E731
        regrows.append({"variant_id": "HOMEHRS-%s-EURUSD-H1" % cname, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": hashlib.sha256(RULES_TEXT[cname].encode()).hexdigest(),
                        "instrument_group": "EURUSD", "timeframe": "H1", "direction": {"W1": "short", "W2": "long", "W3": "both"}[dname], "period": "discovery", "data_hash": dh[:16],
                        "cost_model": "cm-mt5-0.1", "n_trades": int(len(tr)), "win_rate": f(float((rr > 0).mean())), "profit_factor": f(pf), "reward_risk": f(rwr), "max_dd_pct": "", "ann_return_pct": "",
                        "profitable_months_pct": "", "score": "", "passes_gates": ""})
        skipsum.append(sk.assign(definition=cname))
    summ = pd.DataFrame(allsum)
    for p, fn in (("A", stats.pass_a), ("B", stats.pass_b)):
        m = summ["part"] == p
        sh = np.where(summ.loc[m, "mean_net_bp"] > 0, 1.0, 0.0)
        summ.loc[m, "pass_" + p] = fn(summ.loc[m, "trades"].to_numpy(), summ.loc[m, "mean_net_bp"].to_numpy(), summ.loc[m, "t_weekly_net"].to_numpy(), sh, np.array(["H1"] * int(m.sum())))
    wt(summ, "summary.csv")
    wt(pd.DataFrame(allwd), "by_weekday.csv")
    wt(pd.DataFrame(ally), "by_year.csv")
    wt(pd.DataFrame(skipreas), "skipped_by_reason.csv")
    sks = pd.concat(skipsum)
    wt(sks.assign(day=sks["day"].astype(str)), "skipped_legs.csv")
    wt(pd.DataFrame(chg_rows), "changed_vs_unchanged_weeks.csv")
    # weeks of the clock: counts of weekdays by K (description of the mapping used)
    kc = pd.Series([str(HH.clock_k(d_)) for d_ in days]).value_counts().rename_axis("K (None = skipped week, NY = New York + 7 h)").reset_index(name="weekdays")
    wt(kc, "clock_weekdays_by_K.csv")
    allt = pd.concat(trades_all)
    allt = allt.assign(day=allt["day"].astype(str))
    p = TABS / ("hh_%s_trades.csv.gz" % run.run_id)
    with gzip.open(p, "wt", encoding="utf-8", newline="\n") as fh:
        fh.write("# %s\n" % ft + allt.to_csv(index=False, lineterminator="\n", float_format="%.8g"))
    outs.append(str(p))
    # (b) description: mean H1 return by London hour on the measured clock, per part
    lh = [HH.server_epoch_to_london_hour_c(int(x)) for x in u.t]
    ok = np.array([x is not None for x in lh])
    hour = np.array([x[0] if x else -1 for x in lh])
    ldate = np.array([np.datetime64(x[1]) if x else np.datetime64("NaT") for x in lh])
    wd = pd.to_datetime(ldate).weekday
    ret = (u.c - u.o) / u.o * HH.BP
    d = pd.DataFrame({"t": u.t, "lhour": hour, "wd": wd, "ret_bp": ret})
    d = d[ok & (d["wd"] < 5)]
    d["part"] = R14.part_of(d["t"], boundary)
    rows = []
    for h in range(24):
        x = d[d["lhour"] == h]
        row_ = {"london_hour": h}
        for pp, g in (("A", x[x["part"] == "A"]), ("B", x[x["part"] == "B"]), ("all", x)):
            tt, nw, _ = M.weekly_t_events(M.week_index(g["t"].to_numpy()), g["ret_bp"].to_numpy())
            row_.update({"n_" + pp: len(g), "mean_bp_" + pp: g["ret_bp"].mean(), "t_weekly_" + pp: tt})
        rows.append(row_)
    wt(pd.DataFrame(rows), "eurusd_return_by_london_hour_part_measured_clock.csv")
    # (c) side by side with s3aw (read from the logged P3-0190 table, not recomputed)
    old = pd.read_csv(TABS / ("hh_%s_summary.csv" % OLD_RUN), comment="#")
    sb = []
    for cname in ("W1c", "W2c", "W3c"):
        for pp in ("A", "B", "all"):
            o_ = old[(old["definition"] == BASE[cname]) & (old["part"] == pp)].iloc[0]
            n_ = summ[(summ["definition"] == cname) & (summ["part"] == pp)].iloc[0]
            sb.append({"definition": cname, "part": pp, "trades_s3aw": o_["trades"], "gross_bp_s3aw": o_["mean_gross_bp"], "net_bp_s3aw": o_["mean_net_bp"], "t_net_s3aw": o_["t_weekly_net"],
                       "years_pos_s3aw": o_["share_years_pos_net"], "trades_s3ay": n_["trades"], "gross_bp_s3ay": n_["mean_gross_bp"], "net_bp_s3ay": n_["mean_net_bp"], "t_net_s3ay": n_["t_weekly_net"],
                       "years_pos_s3ay": n_["share_years_pos_net"], "pass_s3aw": o_.get("pass_" + pp, np.nan) if pp != "all" else np.nan, "pass_s3ay": n_.get("pass_" + pp, np.nan) if pp != "all" else np.nan})
    wt(pd.DataFrame(sb), "side_by_side_s3aw_vs_s3ay.csv")
    used = pd.DataFrame([{"definition": d_, "part": p_, "distinct_bars_used": int(len(set(g_["i_entry"]) | set(g_["i_exit"])))} for d_, gd in allt.groupby("definition") for p_, g_ in R14.parts_of(gd)])
    wt(used, "bars_used_by_trades.csv")
    reg = pd.DataFrame(regrows)
    reg.to_csv(REG_GZ, index=False, lineterminator="\n", compression="gzip")
    outs.append(str(REG_GZ))
    rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
    cols = {"variant_id": "HOMEHRS-S3AY:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": rules_hash, "instrument_group": "EURUSD", "timeframe": "H1",
            "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": "3"}
    header = pd.read_csv(REGISTRY, nrows=0).columns.tolist()
    line = ",".join(str(cols.get(k, "")) for k in header) + "\n"
    assert line.count(",") == 20 and "\n" not in line[:-1]
    with open(REGISTRY, "ab") as fh:
        fh.write(line.encode("utf-8"))
    runlog.finish_run(run, outs, "ok", notes={"date_range": rng_all, "boundary_epoch": boundary, "boundary_rule": how, "range_A": range_A, "range_B": range_B, "n_definitions_counted": 3,
                                              "wall_seconds": round(time.time() - t0, 1), "registry_detail": str(REG_GZ), "s3aw_run": OLD_RUN})
    print("done %s" % run.run_id, flush=True)


if __name__ == "__main__":
    main()
