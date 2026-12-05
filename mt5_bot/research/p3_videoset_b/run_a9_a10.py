# -*- coding: utf-8 -*-
"""s3az part 1 (programme addendum 17), rows A9 and A10: ONE logged run, P3-0195.
A9  = V5 (three averages, thirds of the account) on NAS100 D1, percent of the account, no stop.
A10 = V6 (the video's EUR/USD short, 9:00 to 13:00 London, stop 1%) on EURUSD H1, basis points, measured clock of addendum 16.

    python research/p3_videoset_b/run_a9_a10.py

Discovery data only, through the main loader (loader rules v5), cost model cm-mt5-0.1. NAS100 D1: the instrument's discovery period as the loader gives it, parts A / B at the boundary of the D1 index cell (fixed 2013-01-01).
EURUSD H1: the cell long:fx_major_minor, parts as P3-0192 (part A to 2012-12-31, part B from 2013-01-01). No parameter, no option: refuses to run when the addendum hash differs, when runs/P3-0195 exists or when the registry
detail file exists. The run ID is fixed (P3-0195; P3-0193 and P3-0194 belong to the other module)."""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_videoset_b")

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
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_trend import libz  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402
from research.p3_videoset_b import v5_thirds as V5  # noqa: E402
from research.p3_videoset_b import v6_eurusd as V6  # noqa: E402

ADDENDUM17 = MT5 / "library" / "00_phase3_programme_addendum17.md"
ADDENDUM17_SHA = "e87bf30308d5624fad60e13bc6b2973d64143735bce107398e2b790dbd587e37"
LOADER_RULES = R14.LOADER_RULES
SCRIPT = "research/p3_videoset_b/run_a9_a10.py"
RUN_ID = "P3-0195"
REG_GZ = MT5 / "reports" / "registry_stage3az_b.csv.gz"
REG_HEADER_FROM = MT5 / "reports" / "registry_stage3ar.csv.gz"
FAMILY = "s3az_videos_part1"
TABS = HERE / "tables"
WDN = R14.WDN
BOUNDARY_EPOCH = 1356998400            # 2013-01-01 00:00, the fixed boundary of both cells
SMOKE_TEST_NOTE = ("yes: two scratch runs of this script (runs root, tables and registry file in the session scratch folder, never in runs/) before this run, to catch crashes; between them only the notes of the run and make_findings.py were touched "
                   "(swap_short added to the notes, a format fix); no rule, parameter, cost or statistic was changed after seeing their figures")
RULES_TEXT = {
    "VID-V5-A9-D1-NAS100": "S3az | V5 | row A9 | NAS100 D1 | at each close the target share is (number of the simple averages of 50, 150 and 200 closes that the close is strictly above) / 3, from the 200th close on; "
                           "a change of the share executed at the next open to share x equity of that open; no rebalancing without a change; no stop, no short, cash earns nothing | percent of the account | "
                           "cm-mt5-0.1 on every change (buy at the ask = open + spread of the bar, sell at the bid; half the round-trip commission on each change) | financing reported separately: nights x today's swap table as it is",
    "VID-V6-A10-H1-EURUSD": "S3az | V6 | row A10 | EURUSD H1 | every weekday Monday-Friday: sell at the open of the H1 bar that starts at 09:00 London time, buy back at the open of the bar that starts at 13:00 London time | "
                            "London to server time on the measured clock of addendum 16 (weeks of 2017-03-13, 2017-03-20, 2017-10-30 skipped) | stop 1% above the fill checked on bar high + spread from the entry bar on, "
                            "exit at the ask open if the bar opens beyond it, else at the stop price | cm-mt5-0.1 (D-035 entry test, spread of the exit bar, commission), no financing | basis points",
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_table(df, tabs, name, footer):
    p = Path(tabs) / name
    p.write_text("# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.6g"), encoding="utf-8", newline="\n")
    return str(p)


def new_run_fixed(runs_root, run_id, **kw):
    """The run record of runlog.new_run with a given ID (the folder must not exist yet): same fields, same files."""
    root = Path(runs_root)
    root.mkdir(parents=True, exist_ok=True)
    (root / run_id).mkdir()
    meta = {"run_id": run_id, "started_utc": runlog.now_utc(), "script": kw["script"], "arguments": [], "data_hash": kw["data_hash"], "export_name": kw["export_name"],
            "cost_model": dl.COST_MODEL, "git_commit": runlog._git_commit(), "status": "running", "outputs": []}
    run = runlog.Run(meta)
    run["dir"] = str(root / run_id)
    runlog._write(run)
    return run


# ====================================================================================================================== V5
def v5_financing_per_bar(u, fs):
    """Financing per unit held through each D1 bar (price units, positive = paid): nights x today's swap table as it is (financing_price of the s3z code, mode 5 for NAS100), bar k opened to bar k + 1 opened.
    The last bar has no next bar: no financing (its rollover lies after the data). Returns (fin_unit, nights, weighted nights)."""
    M_, W_, CP_ = T.bar_cumulatives(u.t, u.c, fs["ratios"])
    k = np.arange(len(u.t) - 1)
    f = T.financing_price(np.ones(len(k), np.int64), k, k + 1, u.o[:-1], M_, W_, CP_, fs)
    return np.r_[np.asarray(f["tab"], float), 0.0], np.r_[np.asarray(f["nights"], float), 0.0], np.r_[np.asarray(f["wn"], float), 0.0]


def v5_run(u, boundary):
    fs = libz.finance_spec("NAS100")
    assert fs is not None and fs["swap_mode"] == 5, "NAS100 swap spec %r" % (fs,)
    fin_unit, nights, wn = v5_financing_per_bar(u, fs)
    assert np.isfinite(fin_unit).all()
    share = V5.target_share(u.c)
    start = int(np.flatnonzero(np.isfinite(share))[0]) + 1
    ones = np.ones(len(u.t))
    sims = {
        ("strategy", "cost"): V5.simulate_account(u.o, u.c, u.sp, u.comm, share, start),
        ("strategy", "cost+fin"): V5.simulate_account(u.o, u.c, u.sp, u.comm, share, start, fin_unit=fin_unit),
        ("strategy", "nocost"): V5.simulate_account(u.o, u.c, u.sp, u.comm, share, start, with_costs=False),
        ("full", "cost"): V5.simulate_account(u.o, u.c, u.sp, u.comm, ones, start),
        ("full", "cost+fin"): V5.simulate_account(u.o, u.c, u.sp, u.comm, ones, start, fin_unit=fin_unit),
        ("full", "nocost"): V5.simulate_account(u.o, u.c, u.sp, u.comm, ones, start, with_costs=False),
    }
    idx = np.arange(len(u.t))
    masks = {"A": (idx >= start) & (u.t < boundary), "B": (idx >= start) & (u.t >= boundary), "all": idx >= start}
    rows, tshare = [], []
    for part, m in masks.items():
        ii = np.flatnonzero(m)
        t_first, t_last = int(u.t[ii[0]]), int(u.t[ii[-1]])
        for name in ("strategy", "full"):
            sc, sf, sn = sims[(name, "cost")], sims[(name, "cost+fin")], sims[(name, "nocost")]
            a, b, z = (V5.equity_stats(x["ret"][ii], t_first, t_last) for x in (sc, sf, sn))
            held = sc["held"][ii]
            pos = held > 0
            row = {"series": name, "part": part, "first_bar": dl.epoch_text(t_first, True), "last_bar": dl.epoch_text(t_last, True), "days": a["n_days"], "years": a["years"],
                   "return_a_year_pct": a["return_a_year_pct"], "max_drawdown_pct": a["max_drawdown_pct"], "ratio": a["ratio"], "total_return_pct": a["total_return_pct"],
                   "changes": int(sc["changed"][ii].sum()), "costs_pct_of_account": 100.0 * float(np.nansum(sc["cost_frac"][ii])),
                   "return_a_year_no_cost_pct": z["return_a_year_pct"],
                   "nights_in_position": int(nights[ii][pos].sum()), "weighted_swap_nights_in_position": float(wn[ii][pos].sum()),
                   "financing_pct_of_account": 100.0 * float(np.nansum(sf["fin_frac"][ii])),
                   "return_a_year_after_financing_pct": b["return_a_year_pct"], "max_drawdown_after_financing_pct": b["max_drawdown_pct"], "ratio_after_financing": b["ratio"],
                   "total_return_after_financing_pct": b["total_return_pct"]}
            rows.append(row)
            if name == "strategy":
                for lv in (0.0, 1 / 3, 2 / 3, 1.0):
                    n_ = int(np.isclose(held, lv).sum())
                    tshare.append({"part": part, "share": "%.4g" % lv if lv in (0.0, 1.0) else ("1/3" if lv < 0.5 else "2/3"), "days": n_, "pct_of_days": 100.0 * n_ / len(held)})
    # by calendar year
    year = pd.to_datetime(u.t, unit="s").year.to_numpy()
    yrows = []
    for y in sorted(set(year[start:])):
        ii = np.flatnonzero((idx >= start) & (year == y))
        t_first, t_last = int(u.t[ii[0]]), int(u.t[ii[-1]])
        r = {"year": int(y), "part": "A" if u.t[ii[-1]] < boundary else "B", "first_bar": dl.epoch_text(t_first, True), "days": len(ii)}
        for name in ("strategy", "full"):
            sc, sf = sims[(name, "cost")], sims[(name, "cost+fin")]
            pre = "" if name == "strategy" else "full_"
            r[pre + "return_pct"] = 100.0 * (np.prod(1 + sc["ret"][ii]) - 1)
            r[pre + "return_after_financing_pct"] = 100.0 * (np.prod(1 + sf["ret"][ii]) - 1)
            r[pre + "max_drawdown_pct"] = V5.equity_stats(sc["ret"][ii], t_first, t_last)["max_drawdown_pct"]
            if name == "strategy":
                r["changes"] = int(sc["changed"][ii].sum())
                r["costs_pct_of_account"] = 100.0 * float(np.nansum(sc["cost_frac"][ii]))
                r["financing_pct_of_account"] = 100.0 * float(np.nansum(sf["fin_frac"][ii]))
                r["days_in_position"] = int((sc["held"][ii] > 0).sum())
        yrows.append(r)
    sc, sf, fc = sims[("strategy", "cost")], sims[("strategy", "cost+fin")], sims[("full", "cost")]
    daily = pd.DataFrame({"date": [dl.epoch_text(int(x), True) for x in u.t], "open": u.o, "close": u.c, "spread": u.sp, "target_share_decided_at_close": share, "share_held_in_bar": sc["held"],
                          "changed_at_open": sc["changed"], "equity_close_after_costs": sc["e_close"], "equity_close_after_costs_and_financing": sf["e_close"], "equity_close_fully_invested": fc["e_close"],
                          "financing_per_unit": fin_unit, "nights": nights})
    daily = daily.iloc[start:]
    info = {"start_index": start, "first_traded_open": dl.epoch_text(int(u.t[start]), True), "first_target_close": dl.epoch_text(int(u.t[start - 1]), True), "swap_long": fs["swap_long"], "swap_short": fs["swap_short"], "swap_mode": fs["swap_mode"],
            "swap_ratios_sun_to_sat": fs["ratios"], "commission_round_trip_price": float(u.comm), "spread_price_min": float(u.sp.min()), "spread_price_max": float(u.sp.max())}
    return pd.DataFrame(rows), pd.DataFrame(tshare), pd.DataFrame(yrows), daily, info


# ====================================================================================================================== V6
def v6_run(u, boundary):
    d0 = dt.datetime.fromtimestamp(int(u.t[0]), dt.timezone.utc).date()
    d1 = dt.datetime.fromtimestamp(int(u.t[-1]), dt.timezone.utc).date()
    days = V6.trading_days(d0, d1)
    bdate = dt.datetime.fromtimestamp(boundary, dt.timezone.utc).date()
    part_of_day = lambda day: "A" if day < bdate else "B"          # noqa: E731
    n_days = {p: sum(1 for x in days if part_of_day(x) == p or p == "all") for p in ("A", "B", "all")}
    tr, sk = V6.build_trades_v6(u.t, u.o, u.h, u.sp, u.ok, u.comm, days)
    tr["year"] = [x.year for x in tr["day"]]
    tr["part"] = R14.part_of(tr["t_entry"], boundary)
    tr["weekday"] = [WDN[x.weekday()] for x in tr["day"]]
    sk["part"] = [part_of_day(x) for x in sk["day"]]
    sk["year"] = [x.year for x in sk["day"]]
    summ, wd_rows, skipreas = [], [], []
    for p, g in R14.parts_of(tr):
        b = R14.block(g)
        sg = sk if p == "all" else sk[sk["part"] == p]
        st = g[g["stopped"]]
        tm = g[~g["stopped"]]
        r_ = {"part": p, "weekdays_in_part": n_days[p], "trades": b["n"], "days_skipped": len(sg), "days_skipped_clock_weeks": int((sg["reason"] == "clock of the week not decidable (addendum 16)").sum()),
              "stopped_trades": int(g["stopped"].sum()), "stop_price_exits": int((g["exit_kind"] == "stop").sum()), "gap_exits": int((g["exit_kind"] == "gap").sum()),
              "stopped_share": float(g["stopped"].mean()), **{k: v for k, v in b.items() if k != "n"},
              "mean_net_bp_stopped": st["net_bp"].mean() if len(st) else np.nan, "mean_net_bp_time_exit": tm["net_bp"].mean() if len(tm) else np.nan}
        summ.append(r_)
        for r2, cnt in sg["reason"].value_counts().items():
            skipreas.append({"part": p, "reason": r2, "days": int(cnt)})
        for w in WDN:
            gw = g[g["weekday"] == w]
            if len(gw):
                wd_rows.append({"part": p, "weekday": w, "n": len(gw), "stopped": int(gw["stopped"].sum()), "mean_gross_bp": gw["gross_bp"].mean(), "mean_net_bp": gw["net_bp"].mean(), "t_weekly_net": R14.block(gw)["t_weekly_net"]})
    summ = pd.DataFrame(summ)
    for p, fn in (("A", stats.pass_a), ("B", stats.pass_b)):
        m = summ["part"] == p
        sh = np.where(summ.loc[m, "mean_net_bp"] > 0, 1.0, 0.0)
        summ.loc[m, "pass_" + p] = fn(summ.loc[m, "trades"].to_numpy(), summ.loc[m, "mean_net_bp"].to_numpy(), summ.loc[m, "t_weekly_net"].to_numpy(), sh, np.array(["H1"] * int(m.sum())))
    yr = []
    for y, g in tr.groupby("year"):
        yr.append({"year": y, "part": g["part"].iloc[0] if g["part"].nunique() == 1 else "A+B", "n": len(g), "stopped": int(g["stopped"].sum()), "mean_gross_bp": g["gross_bp"].mean(), "mean_net_bp": g["net_bp"].mean(),
                   "cost_bp": (g["spread_bp"] + g["comm_bp"]).mean()})
    skipped_weeks = sorted({d_ - dt.timedelta(days=d_.weekday()) for d_ in sk.loc[sk["reason"].str.startswith("clock"), "day"]})
    return tr, sk, summ, pd.DataFrame(wd_rows), pd.DataFrame(yr), pd.DataFrame(skipreas), skipped_weeks, n_days


def v6_vs_logged(tabs_root, summ):
    """The already logged W-definitions, read from their run files (not recomputed): W1c of P3-0192 (sell 05:00 buy back 13:00 London, no stop), the same window as price change in P3-0189, and the mean H1 return by London hour of P3-0192
    for the bars opening at 9, 10, 11, 12. Next to V6 of this run."""
    t = Path(tabs_root)
    rd = lambda n: pd.read_csv(t / n, comment="#")      # noqa: E731
    out = []
    w1 = rd("hh_P3-0192_summary.csv")
    w1 = w1[w1["definition"] == "W1c"]
    for p in ("A", "B", "all"):
        r = w1[w1["part"] == p].iloc[0]
        out.append({"source": "P3-0192 W1c: sell 05:00, buy back 13:00 London, no stop", "part": p, "trades": r["trades"], "mean_gross_bp": r["mean_gross_bp"], "mean_net_bp": r["mean_net_bp"], "t_weekly_net": r["t_weekly_net"],
                    "win_rate_net": r["win_rate_net"], "note": "sell-leg result in bp"})
    w0 = rd("hh_P3-0189_windows_before_costs.csv")
    w0 = w0[(w0["instrument"] == "EURUSD") & (w0["window"] == "05:00-13:00 London")]
    for p in ("A", "B", "all"):
        r = w0[w0["part"] == p].iloc[0]
        out.append({"source": "P3-0189 EURUSD price change 05:00-13:00 London (old clock, before costs)", "part": p, "trades": r["n"], "mean_gross_bp": r["mean_change_bp"], "mean_net_bp": np.nan, "t_weekly_net": r["t_weekly"],
                    "win_rate_net": np.nan, "note": "price change, up = positive (a sell gains the negative of it)"})
    hh = rd("hh_P3-0192_eurusd_return_by_london_hour_part_measured_clock.csv")
    for h in (9, 10, 11, 12):
        r = hh[hh["london_hour"] == h].iloc[0]
        for p in ("A", "B"):
            out.append({"source": "P3-0192 mean H1 return of the bar opening at London %02d:00" % h, "part": p, "trades": r["n_" + p], "mean_gross_bp": r["mean_bp_" + p], "mean_net_bp": np.nan, "t_weekly_net": r["t_weekly_" + p],
                        "win_rate_net": np.nan, "note": "price change of one bar, before costs, up = positive"})
    for p in ("A", "B", "all"):
        r = summ[summ["part"] == p].iloc[0]
        out.append({"source": "P3-0195 V6: sell 09:00, buy back 13:00 London, stop 1%", "part": p, "trades": r["trades"], "mean_gross_bp": r["mean_gross_bp"], "mean_net_bp": r["mean_net_bp"], "t_weekly_net": r["t_weekly_net"],
                    "win_rate_net": r["win_rate_net"], "note": "sell-leg result in bp, this run"})
    return pd.DataFrame(out)


# ====================================================================================================================== main
def main(tabs=None, runs_root=None, reg_gz=None, make_registry_line=False):
    """Logged run when called without arguments. ``tabs`` / ``runs_root`` / ``reg_gz`` exist for the scratch smoke test only (never for the logged run)."""
    t0 = time.time()
    logged = tabs is None and runs_root is None and reg_gz is None
    tabs = Path(tabs) if tabs is not None else TABS
    runs_root = Path(runs_root) if runs_root is not None else runlog.default_runs_root()
    reg_gz = Path(reg_gz) if reg_gz is not None else REG_GZ
    assert sha(ADDENDUM17) == ADDENDUM17_SHA, "addendum 17 hash differs from the frozen one"
    assert H.loader_rules_version() == LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    assert not (runs_root / RUN_ID).exists(), "runs/%s exists already: this run is made once" % RUN_ID
    assert not reg_gz.exists(), "%s exists already: this run is made once" % reg_gz
    dh = dl.data_hash(C.REPO, C.EXPORT)
    assert dh.startswith("8c1cdac9326c644a"), dh
    tabs.mkdir(parents=True, exist_ok=True)
    date = time.strftime("%Y-%m-%d", time.gmtime())
    st, _ = C.cost_tables()
    # ---- NAS100 D1
    cell_d = [c for c in V.cell_rows("D1") if c["track"] == "long" and c["group"] == "index"][0]
    times_d = [H.load_unit(r["file_name"], "D1")["time"].to_numpy(np.int64) for r in cell_d["rows"]]
    bnd_d, share_d, how_d = H.cell_boundary("long", times_d)
    assert (bnd_d, how_d) == (BOUNDARY_EPOCH, "fixed"), "D1 index cell boundary %s %s" % (bnd_d, how_d)
    nas = V.prep_unit([r for r in cell_d["rows"] if r["symbol"] == "NAS100"][0], "D1", st)
    assert nas.frame.attrs.get("broken_bar_rule") == "D-046" and nas.frame.attrs.get("period") == "discovery" and int(nas.t.max()) < dl.DISCOVERY_END < dl.SEALED_FROM
    assert str(nas.frame.attrs.get("price_rule", {}).get("rules_version", "")).startswith("loader rules v5")
    assert bool(nas.ok.all()) and nas.known_comm
    # ---- EURUSD H1 (as P3-0192)
    cell_h = [c for c in V.cell_rows("H1") if c["track"] == "long" and c["group"] == "fx_major_minor"][0]
    times_h = [H.load_unit(r["file_name"], "H1")["time"].to_numpy(np.int64) for r in cell_h["rows"]]
    bnd_h, share_h, how_h = H.cell_boundary("long", times_h)
    assert (bnd_h, how_h) == (BOUNDARY_EPOCH, "fixed"), "H1 cell boundary %s %s" % (bnd_h, how_h)
    eur = V.prep_unit([r for r in cell_h["rows"] if r["symbol"] == "EURUSD"][0], "H1", st)
    assert eur.frame.attrs.get("broken_bar_rule") == "D-046" and eur.frame.attrs.get("period") == "discovery" and int(eur.t.max()) < dl.DISCOVERY_END < dl.SEALED_FROM
    rng_n = "%s .. %s" % (dl.epoch_text(int(nas.t[0]), True), dl.epoch_text(int(nas.t[-1]), True))
    rng_e = "%s .. %s" % (dl.epoch_text(int(eur.t[0]), True), dl.epoch_text(int(eur.t[-1]), True))
    ranges = {"NAS100 D1": {"all": rng_n, "A": "%s .. %s" % (dl.epoch_text(int(nas.t[0]), True), dl.epoch_text(bnd_d - 1, True)), "B": "%s .. %s" % (dl.epoch_text(bnd_d, True), dl.epoch_text(int(nas.t[-1]), True))},
              "EURUSD H1": {"all": rng_e, "A": "%s .. %s" % (dl.epoch_text(int(eur.t[0]), True), dl.epoch_text(bnd_h - 1, True)), "B": "%s .. %s" % (dl.epoch_text(bnd_h, True), dl.epoch_text(int(eur.t[-1]), True))}}
    if logged:
        run = new_run_fixed(runs_root, RUN_ID, script=SCRIPT, data_hash=dh, export_name=C.EXPORT)
    else:
        run = new_run_fixed(runs_root, RUN_ID, script=SCRIPT + " (scratch smoke test)", data_hash=dh, export_name=C.EXPORT)
    run.update(study="S3az-videos-part1-A9-A10", source="real", broken_bar_rule="D-046", loader_rules=LOADER_RULES, addendum17_sha256=ADDENDUM17_SHA, counted=True, n_definitions=2)
    ft = runlog.figure_footer(RUN_ID, dh, "NAS100 D1 %s | EURUSD H1 %s (discovery; part A < %s <= part B)" % (rng_n, rng_e, dl.epoch_text(BOUNDARY_EPOCH, True))) + " | " + LOADER_RULES
    outs = []
    wt = lambda df, name: outs.append(write_table(df, tabs, "vs_%s_%s" % (RUN_ID, name), ft))      # noqa: E731
    # ================================================================ V5 / A9
    s5, tsh, y5, daily, info5 = v5_run(nas, bnd_d)
    wt(s5, "v5_summary.csv")
    wt(tsh, "v5_time_at_share.csv")
    wt(y5, "v5_by_year.csv")
    p = tabs / ("vs_%s_v5_daily.csv.gz" % RUN_ID)
    with gzip.open(p, "wt", encoding="utf-8", newline="\n") as fh:
        fh.write("# %s\n" % ft + daily.to_csv(index=False, lineterminator="\n", float_format="%.8g"))
    outs.append(str(p))
    # ================================================================ V6 / A10
    tr, sk, s6, wd6, y6, skr, skipped_weeks, n_days = v6_run(eur, bnd_h)
    wt(s6, "v6_summary.csv")
    wt(wd6, "v6_by_weekday.csv")
    wt(y6, "v6_by_year.csv")
    wt(skr, "v6_skipped_by_reason.csv")
    wt(pd.DataFrame({"monday_of_skipped_week": [str(x) for x in skipped_weeks]}), "v6_skipped_weeks.csv")
    wt(sk.assign(day=sk["day"].astype(str)), "v6_skipped_days.csv")
    p = tabs / ("vs_%s_v6_trades.csv.gz" % RUN_ID)
    with gzip.open(p, "wt", encoding="utf-8", newline="\n") as fh:
        fh.write("# %s\n" % ft + tr.assign(day=tr["day"].astype(str)).to_csv(index=False, lineterminator="\n", float_format="%.8g"))
    outs.append(str(p))
    wt(v6_vs_logged(HERE.parent / "p3_homehours" / "tables", s6), "v6_next_to_logged_W_definitions.csv")
    # ================================================================ registry detail (2 rows)
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""            # noqa: E731
    all5 = s5[(s5["series"] == "strategy") & (s5["part"] == "all")].iloc[0]
    rr = tr["net_bp"].to_numpy()
    w_, l_ = rr[rr > 0], rr[rr < 0]
    pf = float(w_.sum() / -l_.sum()) if len(l_) and w_.sum() else np.nan
    rwr = float(w_.mean() / -l_.mean()) if len(w_) and len(l_) else np.nan
    base = {"run_id": RUN_ID, "date": date, "phase": "3", "family": FAMILY, "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "score": "", "passes_gates": "", "profitable_months_pct": ""}
    reg = pd.DataFrame([
        {"variant_id": "VID-V5-A9-D1-NAS100", **base, "rules_hash": hashlib.sha256(RULES_TEXT["VID-V5-A9-D1-NAS100"].encode()).hexdigest(), "instrument_group": "NAS100", "timeframe": "D1", "direction": "long",
         "n_trades": int(all5["changes"]), "win_rate": "", "profit_factor": "", "reward_risk": "", "max_dd_pct": f(all5["max_drawdown_pct"]), "ann_return_pct": f(all5["return_a_year_pct"])},
        {"variant_id": "VID-V6-A10-H1-EURUSD", **base, "rules_hash": hashlib.sha256(RULES_TEXT["VID-V6-A10-H1-EURUSD"].encode()).hexdigest(), "instrument_group": "EURUSD", "timeframe": "H1", "direction": "short",
         "n_trades": int(len(tr)), "win_rate": f(float((rr > 0).mean())), "profit_factor": f(pf), "reward_risk": f(rwr), "max_dd_pct": "", "ann_return_pct": ""}])
    cols = pd.read_csv(REG_HEADER_FROM, nrows=0).columns.tolist()
    reg = reg[cols]
    reg.to_csv(reg_gz, index=False, lineterminator="\n", compression="gzip")
    outs.append(str(reg_gz))
    notes = {"date_ranges": ranges, "boundary_epoch": BOUNDARY_EPOCH, "boundary_rule_D1_index_cell": how_d, "boundary_rule_H1_cell": how_h, "share_bars_before_boundary_D1_cell": share_d, "share_bars_before_boundary_H1_cell": share_h,
             "addendum17_sha256": ADDENDUM17_SHA, "data_hash_full": dh, "cost_model": "cm-mt5-0.1", "loader_rules": LOADER_RULES, "n_definitions_counted": 2, "variant_ids": list(reg["variant_id"]),
             "v5": info5, "v6_weekdays_in_part": n_days, "v6_commission_round_trip_price": float(eur.comm), "v6_skipped_clock_weeks_mondays": [str(x) for x in skipped_weeks],
             "smoke_test_before_logged_run": SMOKE_TEST_NOTE if logged else "this is the scratch smoke test", "wall_seconds": round(time.time() - t0, 1), "registry_detail": str(reg_gz), "tables_dir": str(tabs)}
    runlog.finish_run(run, outs, "ok", notes=notes)
    print("done %s%s" % (RUN_ID, "" if logged else " (scratch)"), flush=True)
    return run


if __name__ == "__main__":
    main()
