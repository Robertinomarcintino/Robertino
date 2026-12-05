# -*- coding: utf-8 -*-
"""s3ax (programme addendum 15): the "ICT Unicorn" setup as the free indicator codes it, UN-1 with all defaults, on NAS100 and XAUUSD one-minute bars, plus the random-entry control.
One logged run, P3-0191 (2 counted definitions).

    python research/p3_unicorn/run_unicorn.py            # the logged run (refuses to run twice)
    UNICORN_DRY=1 python research/p3_unicorn/run_unicorn.py   # dry run in a scratch folder: no run id, no registry row, no table in the package

Discovery data only, through the M1 loader (m1loader.load_m1_bars, period discovery; sealed bars refused), cost model cm-mt5-0.1 as the M1 sections apply it (cost-model spread of the
bar, commission, financing for the server midnights held), parts A / B by the harness boundary rule applied to each market's own bar times (track long).
No parameter, no option: the definition is the one of the addendum (sha256 asserted)."""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_unicorn")

import gzip  # noqa: E402
import hashlib  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import m1loader  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search import mining as M  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_settle import settle as ST  # noqa: E402
from research.p3_trend import libz  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402
from research.p3_unicorn import control as CT  # noqa: E402
from research.p3_unicorn import costs as K  # noqa: E402
from research.p3_unicorn import unicorn as U  # noqa: E402
from research.p3_unicorn import verify_independent as VI  # noqa: E402

ADDENDUM = MT5 / "library" / "00_phase3_programme_addendum15.md"
ADDENDUM_SHA = "0bf1442f69d424573ad0672162320d62c9228170945a27fb0ac1d2d90f9c3c51"
M1_RULES_SHA = "885492623f07f45985034d61a938dda6afb0323dea2f11ed17f23887c37479c4"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
SCRIPT = "research/p3_unicorn/run_unicorn.py"
REGISTRY = MT5 / "reports" / "registry.csv"
REG_GZ = MT5 / "reports" / "registry_stage3ax.csv.gz"
FAMILY = "s3ax_unicorn"
EXPECTED_RUN = "P3-0191"
SYMBOLS = ("NAS100", "XAUUSD")
TRACK = "long"
DRY = bool(os.environ.get("UNICORN_DRY"))
CHECK_BARS = 40000
ERA_MIN_BARS = 10000          # a calendar month with at least this many bars is a one-minute month (a month of one-minute bars holds about 25 000 to 30 000)
RULES_TEXT = {
    s: ("S3ax | UN-1 | %s M1 | ICT Unicorn | Flux Charts v3.0 (PUB;cbda48fef60248c29f075c095ab23081) all defaults: swing 10, OB cap 3.5 x ATR(10), FVG Normal 1.5 same type no gap, newest 20 OB per side, 20 FVG, "
        "200 bars untouched, entry at the close of the bar after the overlap bar, stop = 100-bar extreme -/+ 4.75 x ATR(50), target 0.57 x risk, stop wins a double touch, exits from the bar after entry, "
        "gap fills at the open, one trade at a time | bid bars, ask side charged by the cost model | cm-mt5-0.1 with financing | parts A/B by the harness boundary rule (track long) on the market's own bar times" % s)
    for s in SYMBOLS}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_table(df, tabs, name, footer):
    p = tabs / name
    p.write_text("# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.6g"), encoding="utf-8", newline="\n")
    return str(p)


class Sym:
    """Bars, cost-model spread, commission and financing inputs of one symbol (as common_st.Sym of the M1 sections, without their session table)."""

    def __init__(self, sym):
        self.sym = sym
        df = m1loader.load_m1_bars(sym, period="discovery")
        assert df["time"].iloc[-1] < m1loader.SEALED_FROM and int(df["time"].iloc[-1]) < dl.DISCOVERY_END
        self.attrs = dict(df.attrs)
        self.t = np.array(df["time"], dtype=np.int64, copy=True)
        self.o, self.h, self.l, self.c = (ST.wr(df[k]) for k in ("open", "high", "low", "close"))
        self.point = float(df.attrs["point"])
        st, _ = C.cost_tables()
        hourly, ov = H.hourly_table(st, sym)
        pts, _ok = V.effective_spread_d035(hourly, ov, self.t, "M1")
        assert abs(float(st.points[sym]) - self.point) < 1e-12
        self.sp = ST.wr(pts * float(st.points[sym]))
        comm, known = C.commission_price_table(sym)
        self.comm = float(comm[sym])
        self.comm_known = bool(known)
        self.fs = libz.finance_spec(sym)
        assert self.fs is not None
        self.M, self.W, self.CP = T.bar_cumulatives(self.t, self.c, self.fs["ratios"])
        self.boundary, self.share_before, self.how = H.cell_boundary(TRACK, [self.t])
        ym = pd.Series(1, index=pd.to_datetime(self.t, unit="s").to_period("M")).groupby(level=0).sum()
        first_dense = ym[ym >= ERA_MIN_BARS].index[0]
        self.m1_start = int(self.t[np.searchsorted(self.t, int(first_dense.start_time.timestamp()))])


def evaluate(sd, ie, ix, side, entry, exitp, stop, reason, atr_l):
    """Trade table with R, percent, costs, financing and holding. Open trades (ix < 0) must be removed by the caller."""
    ie, ix = np.asarray(ie, np.int64), np.asarray(ix, np.int64)
    side = np.asarray(side, np.int64)
    fill = np.where(side > 0, entry + sd.sp[ie], entry)
    f = T.financing_price(side, ie, ix, fill, sd.M, sd.W, sd.CP, sd.fs)
    assert np.all(np.isfinite(f["tab"]))
    r = K.price_trades(side, ie, ix, entry, exitp, stop, sd.sp, sd.comm, f["tab"])
    d = pd.DataFrame({"side": side, "i_entry": ie, "i_exit": ix, "t_entry": sd.t[ie], "t_exit": sd.t[ix], "entry": entry, "stop": stop, "exit": exitp, "reason": reason, "nights": f["nights"]})
    for k in ("risk", "gross_px", "spread_px", "fin_px", "gross_r", "net_nofin_r", "net_r", "cost_r", "fin_r", "gross_pct", "net_nofin_pct", "net_pct"):
        d[k] = r[k]
    d["risk_atr50"] = r["risk"] / atr_l[ie]
    d["risk_pct"] = r["risk"] / entry * 100.0
    d["hold_h"] = (sd.t[ix] - sd.t[ie]) / 3600.0
    d["year"] = pd.to_datetime(d["t_entry"], unit="s").dt.year
    d["part"] = np.where(d["t_entry"] < sd.boundary, "A", "B")
    d["era"] = np.where(d["t_entry"] >= sd.m1_start, "M1", "coarse")
    d["win_gross"] = d["gross_r"] > 0
    d["win_net"] = d["net_r"] > 0
    return d


def block(g):
    n = len(g)
    if n == 0:
        return {"trades": 0}
    wk = M.week_index(g["t_entry"].to_numpy())
    tg, nw, _ = M.weekly_t_events(wk, g["gross_r"].to_numpy())
    tn, _, _ = M.weekly_t_events(wk, g["net_r"].to_numpy())
    return {"trades": n, "long_share": float((g["side"] > 0).mean()), "win_rate_gross": float(g["win_gross"].mean()), "win_rate_net": float(g["win_net"].mean()),
            "mean_gross_r": g["gross_r"].mean(), "mean_net_nofin_r": g["net_nofin_r"].mean(), "mean_net_r": g["net_r"].mean(),
            "mean_gross_pct": g["gross_pct"].mean(), "mean_net_nofin_pct": g["net_nofin_pct"].mean(), "mean_net_pct": g["net_pct"].mean(),
            "t_weekly_gross": tg, "t_weekly_net": tn, "n_weeks": nw, "median_hold_h": g["hold_h"].median(), "p90_hold_h": g["hold_h"].quantile(0.9),
            "share_over_break": float((g["nights"] > 0).mean()), "cost_roundtrip_r": g["cost_r"].mean(), "financing_r": g["fin_r"].mean(),
            "median_risk_atr50": g["risk_atr50"].median(), "median_risk_pct": g["risk_pct"].median()}


def scopes(d):
    for part in ("A", "B", "A+B"):
        for sc in ("all bars as loaded", "one-minute months only"):
            g = d if part == "A+B" else d[d["part"] == part]
            if sc != "all bars as loaded":
                g = g[g["era"] == "M1"]
            yield part, sc, g


def main():
    t0 = time.time()
    a_sha = sha(ADDENDUM)
    assert a_sha == ADDENDUM_SHA, "addendum 15 hash %s differs from the frozen one" % a_sha
    assert hashlib.sha256(m1loader.M1_RULES.encode()).hexdigest() == M1_RULES_SHA, "M1 loader rules changed"
    assert H.loader_rules_version() == LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    if not DRY:
        assert not REG_GZ.exists(), "%s exists already: this section runs once" % REG_GZ
        assert EXPECTED_RUN not in pd.read_csv(REGISTRY, usecols=["run_id"])["run_id"].values
    scratch = Path(tempfile.mkdtemp(prefix="unicorn_dry_")) if DRY else None
    tabs = (scratch / "tables") if DRY else HERE / "tables"
    tabs.mkdir(exist_ok=True, parents=True)
    runs_root = scratch / "runs" if DRY else None
    dh = m1loader.m1_data_hash()
    syms = {s: Sym(s) for s in SYMBOLS}
    rng_a = {s: "%s .. %s" % (dl.epoch_text(int(sd.t[0]), True), dl.epoch_text(sd.boundary - 1, True)) for s, sd in syms.items()}
    rng_b = {s: "%s .. %s" % (dl.epoch_text(sd.boundary, True), dl.epoch_text(int(sd.t[-1]), True)) for s, sd in syms.items()}
    rng_all = "%s .. %s" % (dl.epoch_text(min(int(sd.t[0]) for sd in syms.values()), True), dl.epoch_text(max(int(sd.t[-1]) for sd in syms.values()), True))
    run = runlog.new_run("P3", script=SCRIPT, args=[], data_hash=dh, export_name=m1loader.M1_EXPORT_NAME, runs_root=runs_root)
    if not DRY:
        assert run.run_id == EXPECTED_RUN, run.run_id
    run.update(study="S3ax-unicorn", source="real", loader_rules=LOADER_RULES, m1_rules_sha256=M1_RULES_SHA, addendum15_sha256=a_sha, counted=True, n_definitions=2, dry=DRY)
    footer = runlog.figure_footer(run.run_id, dh, "NAS100 + XAUUSD M1 " + rng_all + " (discovery)") + " | " + LOADER_RULES
    outs = []
    rows, yrows, crows, drows, kcounts, bars_rows, odd_rows, trade_frames, reg_rows, check_rows = [], [], [], [], [], [], [], [], [], []
    for si, s in enumerate(SYMBOLS):
        sd = syms[s]
        n = len(sd.t)
        tr, stt, _ev, ser = U.simulate(sd.o, sd.h, sd.l, sd.c)
        nt_all = len(tr["side"])
        closed = tr["i_exit"] >= 0
        d = evaluate(sd, tr["i_entry"][closed], tr["i_exit"][closed], tr["side"][closed], tr["entry"][closed], tr["exit"][closed], tr["stop"][closed], tr["reason"][closed], ser["atr_l"])
        d.insert(0, "symbol", s)
        d["i_sig"] = tr["i_sig"][closed]
        d["ob_side"] = tr["ob_side"][closed]
        trade_frames.append(d)
        names = ("swing_highs_made", "swing_lows_made", "order_blocks_made", "order_blocks_over_3.5ATR", "breakers_made", "breakers_deleted", "fvg_made", "fvg_closed_through", "fvg_untouched_200", "fvg_dropped_by_cap_20",
                 "match_pairs_while_waiting_all_bars", "setups_with_overlap", "entries_skipped_stop_undefined", "trade_open_at_data_end")
        kc = {"symbol": s, "bars": n, "trades_total": nt_all, "trades_closed": int(closed.sum())}
        kc.update({k: int(stt[j]) for j, k in enumerate(names)})
        kcounts.append(kc)
        # bars used
        for p, m in (("A", sd.t < sd.boundary), ("B", sd.t >= sd.boundary)):
            tt = sd.t[m]
            bars_rows.append({"symbol": s, "part": p, "first_bar": dl.epoch_text(int(tt[0])), "last_bar": dl.epoch_text(int(tt[-1])), "bars": int(m.sum()), "bars_in_one_minute_months": int((tt >= sd.m1_start).sum()),
                              "boundary_rule": sd.how, "share_bars_before_fixed_2013": sd.share_before, "one_minute_months_start": dl.epoch_text(sd.m1_start), "commission_established": sd.comm_known,
                              "round_trip_commission_price": sd.comm})
        for scp, sc, g in scopes(d):
            rows.append({"symbol": s, "part": scp, "scope": sc, "kind": "UN-1", **block(g)})
        for (p, y), g in d.groupby(["part", "year"]):
            yrows.append({"symbol": s, "part": p, "year": y, "trades": len(g), "mean_gross_r": g["gross_r"].mean(), "mean_net_r": g["net_r"].mean(), "win_rate_gross": g["win_gross"].mean(),
                          "bars_per_day_median_year": np.nan})
        # ---- control: strata = (part, era) with the counts and long share of UN-1 in that stratum; candidates = bars with a defined stop
        cand_ok = np.isfinite(ser["atr_l"]) & np.isfinite(ser["ll"]) & np.isfinite(ser["hh"])
        cand_ok[-1] = False
        bar_part = np.where(sd.t < sd.boundary, "A", "B")
        bar_era = np.where(sd.t >= sd.m1_start, "M1", "coarse")
        strata = []
        for p in ("A", "B"):
            for e in ("coarse", "M1"):
                g = d[(d["part"] == p) & (d["era"] == e)]
                if len(g):
                    cand = np.flatnonzero(cand_ok & (bar_part == p) & (bar_era == e))
                    strata.append((p, e, cand, len(g), int((g["side"] > 0).sum())))
        draws = []
        for k in range(CT.N_DRAWS):
            rng = np.random.default_rng([CT.SEED, si, k])
            mask = np.zeros(n, bool)
            out = CT.draw(sd.o, sd.h, sd.l, sd.c, ser["ll"], ser["hh"], ser["atr_l"], [(st_[2], st_[3], st_[4]) for st_ in strata], rng, mask)
            cd = evaluate(sd, out["ie"], out["ix"], out["side"], out["entry"], out["exit"], out["stop"], out["reason"], ser["atr_l"])
            cd.insert(0, "draw", k)
            cd.insert(0, "symbol", s)
            draws.append(cd)
            drows.append({"symbol": s, "draw": k, "entries_wanted": sum(x[3] for x in strata), "entries_placed": len(cd), "skipped_bars": out["n_skipped_bars"]})
            for scp, sc, g in scopes(cd):
                crows.append({"symbol": s, "draw": k, "part": scp, "scope": sc, **block(g)})
        # independent check: the plain-python port on a slice of one-minute bars (state starts at the slice's first bar in both) must give the same trades
        i0 = int(np.searchsorted(sd.t, sd.m1_start))
        sl = slice(i0, i0 + CHECK_BARS)
        trs = U.simulate(sd.o[sl], sd.h[sl], sd.l[sl], sd.c[sl])[0]
        prs = VI.run(sd.o[sl], sd.h[sl], sd.l[sl], sd.c[sl])
        same = len(trs["side"]) == len(prs) and all(
            (int(trs["side"][k]), int(trs["i_entry"][k]), int(trs["i_exit"][k]) if p_["exit"] is not None else -1) == (p_["dir"], p_["ie"], p_["ix"] if p_["exit"] is not None else -1)
            and abs(trs["stop"][k] - p_["sl"]) < 1e-9 and abs(trs["target"][k] - p_["tp"]) < 1e-9 for k, p_ in enumerate(prs))
        check_rows.append({"symbol": s, "slice_bars": CHECK_BARS, "trades_numba": len(trs["side"]), "trades_plain_python": len(prs), "identical": bool(same)})
        assert same, "plain-python port differs from unicorn.py on %s" % s
        odd_rows.append({"symbol": s, "median_risk_atr50": d["risk_atr50"].median(), "p10_risk_atr50": d["risk_atr50"].quantile(0.1), "p90_risk_atr50": d["risk_atr50"].quantile(0.9),
                         "median_risk_pct": d["risk_pct"].median(), "p90_risk_pct": d["risk_pct"].quantile(0.9),
                         "trades_in_one_minute_months": int((d["era"] == "M1").sum()), "trading_days_in_one_minute_months": int(len(np.unique(sd.t[sd.t >= sd.m1_start] // 86400))),
                         "target_exits": int(d["reason"].isin([U.X_TARGET, U.X_GAP_TARGET]).sum()), "stop_exits": int((d["reason"] == U.X_STOP).sum()), "gap_stop_exits": int((d["reason"] == U.X_GAP_STOP).sum()),
                         "gap_target_exits": int((d["reason"] == U.X_GAP_TARGET).sum()), "long_trades": int((d["side"] > 0).sum()), "short_trades": int((d["side"] < 0).sum()),
                         "entry_bar_not_next_minute": int(((sd.t[d["i_entry"].to_numpy()] - sd.t[d["i_sig"].to_numpy()]) != 60).sum()),
                         "exit_bar_gap_over_1min_after_entry": int((d["hold_h"] > 24).sum())})
        trade_frames.append(pd.concat(draws).assign(kind="control"))
        # registry detail row (both parts pooled, net R with financing)
        rr_ = d["net_r"].to_numpy()
        w_, l_ = rr_[rr_ > 0], rr_[rr_ < 0]
        f = lambda x: "%.6g" % x if np.isfinite(x) else ""            # noqa: E731
        reg_rows.append({"variant_id": "UN-1-%s-M1" % s, "run_id": run.run_id, "date": time.strftime("%Y-%m-%d", time.gmtime()), "phase": "3", "family": FAMILY,
                         "rules_hash": hashlib.sha256(RULES_TEXT[s].encode()).hexdigest(), "instrument_group": s, "timeframe": "M1", "direction": "both", "period": "discovery",
                         "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(len(d)), "win_rate": f(float((rr_ > 0).mean())),
                         "profit_factor": f(float(w_.sum() / -l_.sum()) if len(l_) and w_.sum() else np.nan), "reward_risk": f(float(w_.mean() / -l_.mean()) if len(w_) and len(l_) else np.nan),
                         "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
        print("done %s: %d bars, %d trades (%d closed), %.1fs" % (s, n, nt_all, int(closed.sum()), time.time() - t0), flush=True)

    summ = pd.DataFrame(rows)
    ctab = pd.DataFrame(crows)
    # control summary: mean and spread over the 20 draws
    cs = []
    for (s, p, sc), g in ctab.groupby(["symbol", "part", "scope"], sort=False):
        row = {"symbol": s, "part": p, "scope": sc, "draws": len(g)}
        for col in ("trades", "long_share", "win_rate_gross", "win_rate_net", "mean_gross_r", "mean_net_nofin_r", "mean_net_r", "mean_gross_pct", "mean_net_pct", "t_weekly_net", "median_hold_h", "share_over_break", "cost_roundtrip_r"):
            if col in g:
                x = g[col].astype(float)
                row[col + "_mean"] = x.mean()
                if col in ("mean_gross_r", "mean_net_r", "mean_net_pct", "win_rate_gross", "trades"):
                    row[col + "_sd"] = x.std(ddof=1)
                    row[col + "_min"] = x.min()
                    row[col + "_max"] = x.max()
        cs.append(row)
    cs = pd.DataFrame(cs)
    # comparison with UN-1
    comp = []
    for r in rows:
        c = cs[(cs["symbol"] == r["symbol"]) & (cs["part"] == r["part"]) & (cs["scope"] == r["scope"])]
        if not len(c) or r["trades"] == 0:
            continue
        c = c.iloc[0]
        comp.append({"symbol": r["symbol"], "part": r["part"], "scope": r["scope"], "un1_trades": r["trades"], "un1_mean_net_r": r["mean_net_r"], "control_mean_net_r": c["mean_net_r_mean"],
                     "control_min_net_r": c["mean_net_r_min"], "control_max_net_r": c["mean_net_r_max"], "draws_at_or_above_un1": int((ctab[(ctab["symbol"] == r["symbol"]) & (ctab["part"] == r["part"]) & (ctab["scope"] == r["scope"])]["mean_net_r"] >= r["mean_net_r"]).sum()),
                     "un1_mean_gross_r": r["mean_gross_r"], "control_mean_gross_r": c["mean_gross_r_mean"], "un1_win_rate_gross": r["win_rate_gross"], "control_win_rate_gross": c["win_rate_gross_mean"]})
    comp = pd.DataFrame(comp)
    outs.append(write_table(summ, tabs, "un_%s_summary.csv" % run.run_id, footer))
    outs.append(write_table(pd.DataFrame(yrows).drop(columns=["bars_per_day_median_year"]), tabs, "un_%s_by_year.csv" % run.run_id, footer))
    outs.append(write_table(cs, tabs, "un_%s_control_summary.csv" % run.run_id, footer))
    outs.append(write_table(comp, tabs, "un_%s_vs_control.csv" % run.run_id, footer))
    outs.append(write_table(ctab, tabs, "un_%s_control_draws.csv" % run.run_id, footer))
    outs.append(write_table(pd.DataFrame(drows), tabs, "un_%s_control_placement.csv" % run.run_id, footer))
    outs.append(write_table(pd.DataFrame(kcounts), tabs, "un_%s_state_counts.csv" % run.run_id, footer))
    outs.append(write_table(pd.DataFrame(bars_rows), tabs, "un_%s_bars_used.csv" % run.run_id, footer))
    outs.append(write_table(pd.DataFrame(check_rows), tabs, "un_%s_independent_check.csv" % run.run_id, footer))
    outs.append(write_table(pd.DataFrame(odd_rows), tabs, "un_%s_oddities.csv" % run.run_id, footer))
    # bars per year and share of one-minute spacing
    by = []
    for s, sd in syms.items():
        dt_ = np.diff(sd.t, prepend=sd.t[0] - 60)
        yy = pd.to_datetime(sd.t, unit="s").year
        by.append(pd.DataFrame({"symbol": s, "year": yy, "one_min": dt_ == 60}).groupby(["symbol", "year"]).agg(bars=("one_min", "size"), share_one_minute_spacing=("one_min", "mean")).reset_index())
    outs.append(write_table(pd.concat(by), tabs, "un_%s_bars_per_year.csv" % run.run_id, footer))
    # trades (UN-1 only) into the run folder; compact copy in the package tables (ignored by git)
    un1 = pd.concat([x for x in trade_frames if "kind" not in x.columns])
    p = run.dir / ("trades_UN-1_%s.csv.gz" % run.run_id)
    with gzip.open(p, "wt", encoding="utf-8", newline="\n") as fh:
        fh.write("# %s\n" % footer + un1.to_csv(index=False, lineterminator="\n", float_format="%.8g"))
    outs.append(str(p))
    p2 = tabs / ("un_%s_trades.csv.gz" % run.run_id)
    with gzip.open(p2, "wt", encoding="utf-8", newline="\n") as fh:
        fh.write("# %s\n" % footer + un1.to_csv(index=False, lineterminator="\n", float_format="%.8g"))
    outs.append(str(p2))
    reg = pd.DataFrame(reg_rows)
    if not DRY:
        reg.to_csv(REG_GZ, index=False, lineterminator="\n", compression="gzip")
        outs.append(str(REG_GZ))
        rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
        cols = {"variant_id": "UNICORN-S3AX:%s" % run.run_id, "run_id": run.run_id, "date": time.strftime("%Y-%m-%d", time.gmtime()), "phase": "3", "family": FAMILY, "rules_hash": rules_hash,
                "instrument_group": "NAS100/XAUUSD", "timeframe": "M1", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": "2"}
        header = pd.read_csv(REGISTRY, nrows=0).columns.tolist()
        line = ",".join(str(cols.get(k, "")) for k in header) + "\n"
        assert line.count(",") == 20 and "\n" not in line[:-1]
        with open(REGISTRY, "ab") as fh:
            fh.write(line.encode("utf-8"))
    runlog.finish_run(run, outs, "ok", notes={"date_range": rng_all, "range_A": rng_a, "range_B": rng_b, "boundary_epoch": {s: syms[s].boundary for s in SYMBOLS}, "boundary_rule": {s: syms[s].how for s in SYMBOLS},
                                              "one_minute_months_start": {s: dl.epoch_text(syms[s].m1_start) for s in SYMBOLS}, "n_definitions_counted": 2, "wall_seconds": round(time.time() - t0, 1),
                                              "registry_detail": str(REG_GZ) if not DRY else None, "control_seed": CT.SEED, "control_draws": CT.N_DRAWS})
    print("done %s%s tables in %s" % (run.run_id, " (dry)" if DRY else "", tabs), flush=True)


if __name__ == "__main__":
    main()
