#!/usr/bin/env python3
"""DT-011: D-061 (programme v1.26) effect on index instruments and the D1 open-equals-previous-close table. Discovery only, one process.
Outputs reports/d061_candidates.csv, d061_by_timeframe.csv, d061_cells.csv, d1_open_equals_prev_close.csv, d1_open_equals_prev_close_summary.md,
runs/DT-011/run.json. Nothing is changed in the data."""
import json, sys, time
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl, runlog, price_rules as PR  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
R = MT5 / "reports"
RID = "DT-011"
MAIN_IDX = ["US500", "US30", "NAS100", "GER40", "UK100", "FRA40", "JPN225", "HK50", "EUSTX50", "AUS200", "SPA35"]


def d1_core(fn):
    return H.apply_broken_bar_rule(H._load_unit_core(fn, "D1", C.REPO, C.EXPORT), fn, "D1")


def candidates(g):
    """Every reverting >=10% bar on every index instrument (except VIX) with its largest other-index move on the three days."""
    corro = H.index_corroboration(C.REPO, C.EXPORT)
    rows = []
    for r in g.itertuples():
        if r.symbol in H.D057_EXEMPT:
            continue
        try:
            b = d1_core(r.file_name)
        except Exception as e:      # noqa: BLE001
            rows.append(dict(symbol=r.symbol, note="no D1 discovery history: %s" % type(e).__name__)); continue
        c = b["close"].to_numpy(np.float64); tm = b["time"].to_numpy(np.int64); dd = tm // 86400
        others = [x for x in corro if x[0] != r.file_name]
        for t in PR.reverting_jump_bars(c):
            m, nm, day = PR.other_moves(dd[t], dd[t - 1], dd[t + 1], others)
            # descriptive variant (NOT a loader rule): an other-index move counts only if its previous bar is at most 4 calendar days earlier
            oc = [(x[0], x[1], np.where(np.concatenate([[False], np.diff(x[1]) <= 4]), x[2], np.nan)) for x in others]
            m2, nm2, _ = PR.other_moves(dd[t], dd[t - 1], dd[t + 1], oc)
            rows.append(dict(symbol=r.symbol, file_name=r.file_name, track=r.track, date=str(pd.Timestamp(int(tm[t]), unit="s").date()),
                             move=c[t] / c[t - 1] - 1, next_move=c[t + 1] / c[t] - 1, largest_other_move=m, other_symbol=nm,
                             other_day=str(pd.Timestamp(int(day) * 86400, unit="s").date()) if day is not None else "",
                             n_others_with_bar=sum(1 for x in others if np.isin(dd[[t - 1, t, t + 1]], x[1]).any()),
                             caught_d061=int(m < PR.OTHER_MOVE), variant_largest_other_move_consecutive_bars=m2, variant_other_symbol=nm2, variant_would_catch=int(m2 < PR.OTHER_MOVE),
                             caught_d057=int(t in PR.d057_bars(b["open"].to_numpy(np.float64), c)), note=""))
    return pd.DataFrame(rows)


def main():
    t0 = time.time()
    run = {"run_id": RID, "started_utc": runlog.now_utc(), "script": "research/p3_search/scan_d061_and_gaps.py", "arguments": [],
           "data_hash": dl.data_hash(C.REPO, C.EXPORT), "export_name": C.EXPORT, "cost_model": dl.COST_MODEL, "git_commit": None,
           "status": "running", "outputs": [], "rules_version": H.loader_rules_version(), "programme": "v1.26"}
    rd = MT5 / "runs" / RID; rd.mkdir(parents=True, exist_ok=True)
    (rd / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    g = pd.read_csv(R / "universe_groups.csv")
    gi = g[(g["group"] == "index") & g["track"].isin(["long", "recent"])].sort_values("symbol")
    cand = candidates(gi)
    cand.to_csv(R / "d061_candidates.csv", index=False)
    print(cand.to_string())
    # effect of D-061 on top of D-057: bars dropped by timeframe, per instrument
    tfrows = []
    for r in gi.itertuples():
        if r.symbol in H.D057_EXEMPT:
            continue
        i57 = H.price_step_info(r.file_name)
        by = i57["by_rule"]
        if "D-061" not in by:
            continue
        t57 = None
        if "D-057" in by:
            b = d1_core(r.file_name)
            idx = PR.d057_bars(b["open"].to_numpy(np.float64), b["close"].to_numpy(np.float64))
            t57 = int(b["time"].to_numpy(np.int64)[idx[-1]])
        for tf in ("M15", "H1", "H4", "D1"):
            try:
                a = H.load_unit(r.file_name, tf, price_step_rules=False)
            except Exception:      # noqa: BLE001
                continue
            before = len(a) if t57 is None else int((a["time"].to_numpy(np.int64) >= t57 + 86400).sum())
            try:
                n1 = len(H.load_unit(r.file_name, tf))
            except H.NoHistory:
                n1 = 0
            tfrows.append(dict(symbol=r.symbol, file_name=r.file_name, group="index", track=r.track, timeframe=tf, d061_days=";".join(by["D-061"]["days"]),
                               bars_all=len(a), bars_after_d057_only=before, bars_after_v4=n1, extra_bars_dropped_by_d061=before - n1,
                               first_bar_v4=str(pd.Timestamp(int(H.load_unit(r.file_name, tf)["time"].iloc[0]), unit="s")) if n1 else ""))
    tfd = pd.DataFrame(tfrows); tfd.to_csv(R / "d061_by_timeframe.csv", index=False)
    print(tfd.to_string())
    cells = pd.read_csv(MT5 / "research/p3_search/tables/s1_cells.csv", comment="#")
    ug = C.universe_table(); crow = []
    for tf in ("H1", "H4", "D1"):
        for tr, grp, d in C.active_groups(ug, tf):
            syms = set(d["symbol"])
            d = d[~d["symbol"].apply(lambda s: s.endswith("-24") and s[:-3] in syms)]
            m = tfd[(tfd.timeframe == tf) & tfd.file_name.isin(d["file_name"])] if len(tfd) else tfd
            if not len(m):
                continue
            cr = cells[(cells.tf == tf) & (cells.track == tr) & (cells.group == grp)]
            nb = int(cr["n_bars"].iloc[0]) if len(cr) else np.nan
            crow.append(dict(tf=tf, track=tr, group=grp, instruments_in_cell=len(d), touched=len(m), touched_names=";".join(m["symbol"]),
                             extra_bars_dropped=int(m["extra_bars_dropped_by_d061"].sum()), cell_bars_stage1=nb,
                             share_of_cell_bars=m["extra_bars_dropped_by_d061"].sum() / nb if nb == nb else np.nan, in_stage1_cells=int(len(cr) > 0)))
    cd = pd.DataFrame(crow); cd.to_csv(R / "d061_cells.csv", index=False); print(cd.to_string())
    # ---- table: D1 open equals previous close, per instrument and year
    cls = g[g["track"].isin(["long", "recent"]) & (g["group"].isin(["index", "commodity", "etf_us"]) | g["group"].str.startswith("share_"))]
    rows = []
    for r in cls.sort_values(["group", "symbol"]).itertuples():
        try:
            b = H.load_unit(r.file_name, "D1")
            pt = dl.load_bars(C.REPO, C.EXPORT, "D1", r.file_name).attrs.get("point")
        except Exception:      # noqa: BLE001
            continue
        o = b["open"].to_numpy(np.float64); c = b["close"].to_numpy(np.float64)
        tol = float(pt) if pt and pt > 0 else None
        gap = np.abs(o[1:] - c[:-1]) <= (tol * (1 + 1e-9) if tol else 1e-9 * np.abs(c[:-1]))
        yr = pd.to_datetime(b["time"].to_numpy(np.int64)[1:], unit="s").year
        df = pd.DataFrame({"y": yr, "e": gap})
        for y, x in df.groupby("y"):
            rows.append(dict(symbol=r.symbol, group=r.group, track=r.track, year=int(y), bars=int(len(x)), share_open_eq_prev_close=float(x["e"].mean()),
                             tick_used=tol if tol else "1e-9 relative"))
    tb = pd.DataFrame(rows); tb.to_csv(R / "d1_open_equals_prev_close.csv", index=False)
    tb["cls"] = np.where(tb.group.str.startswith("share_"), "share", tb.group)
    lines = ["# D1 open equals previous close (run %s, data %s, discovery, loader %s)" % (RID, run["data_hash"][:16], H.loader_rules_version()), "",
             "Share of D1 bars whose open is within one tick (point size) of the previous bar close; no usable gaps when share >= 20%.", ""]
    lines.append("| class | instrument-years | instrument-years with share >= 20% |"); lines.append("|---|---|---|")
    for k, x in tb.groupby("cls"):
        lines.append("| %s | %d | %d |" % (k, len(x), int((x.share_open_eq_prev_close >= 0.2).sum())))
    lines += ["", "First calendar year below 20% (the first year from which the share stays below 20% in brackets), main indices and commodities:", "",
              "| instrument | first year below 20% | years >= 20% | stays below from |", "|---|---|---|---|"]
    for nm, grp in [(n, "index") for n in MAIN_IDX] + [(s, "commodity") for s in sorted(set(tb[tb.group == "commodity"].symbol))]:
        x = tb[(tb.symbol == nm) & (tb.group == grp)].sort_values("year")
        if not len(x):
            continue
        low = x[x.share_open_eq_prev_close < 0.2]
        stay = ""
        for y in x.year:
            if (x[x.year >= y].share_open_eq_prev_close < 0.2).all():
                stay = int(y); break
        lines.append("| %s | %s | %s | %s |" % (nm, int(low.year.iloc[0]) if len(low) else "none", ",".join(str(int(y)) for y in x[x.share_open_eq_prev_close >= 0.2].year) or "-", stay))
    (R / "d1_open_equals_prev_close_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    outs = ["d061_candidates.csv", "d061_by_timeframe.csv", "d061_cells.csv", "d1_open_equals_prev_close.csv", "d1_open_equals_prev_close_summary.md"]
    run.update(status="ok", finished_utc=runlog.now_utc(), outputs=[str(R / n) for n in outs],
               notes={"wall_seconds": round(time.time() - t0), "date_range": "discovery (long to 2018-12-31, recent to 2021-12-31); nothing from 2025-12-01"})
    (rd / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
