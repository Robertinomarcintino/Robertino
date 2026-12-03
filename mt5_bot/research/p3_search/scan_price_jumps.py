#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Price-level scan (I-024, I-025). SCAN AND REPORT ONLY: the loader and every rule stay as they are, no bar is changed.

  python -I research/p3_search/scan_price_jumps.py

Discovery data only, through harness.load_unit (history start D-034, broken-bar rule D-046 on, i.e. the frames research
sees), one process. Part 1: D-051 on D1 of forex / index / commodity. Part 2: every share D1 close-to-close move with
ratio <= 0.70 or >= 1.40 (groups share_*; the -24 copies included; etf_us is not a share group and is not scanned).
Part 3: history lost under R-a (start after the last split-like gap) and R-b (start after the last flagged move of any
kind), cells touched. Outputs reports/price_jumps_{d051,shares,summary}.csv and runs/DT-008/run.json.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402

R = MT5 / "reports"
JUMP = 0.10
D051_GROUPS = {"fx_major_minor", "fx_cross", "fx_exotic", "index", "commodity"}
LO, HI = 0.70, 1.40
SPLIT_TOL = 0.02
VOL_WIN = 20
VOL_UNUSUAL = 3.0
REV_BARS = 5
GAP_SHARE = 0.8
RANGE_ORDINARY = 3.0
SPLIT_SET = sorted(set([1.0 / n for n in range(2, 11)] + [float(n) for n in range(2, 11)] +
                       [2 / 3, 3 / 4, 4 / 5, 3 / 2, 4 / 3, 5 / 4]))


def iso(t):
    return pd.Timestamp(int(t), unit="s").strftime("%Y-%m-%d")


def reverting_jump_bars(c):
    """D-051 (same construction as p3_portfolio.universe.reverting_jump_bars): indices t of bars whose close-to-close move
    is >= 10% of the previous close and is reversed by at least half of the move on the next bar."""
    c = np.asarray(c, np.float64)
    if len(c) < 3:
        return np.zeros(0, np.int64)
    mv = c[1:-1] - c[:-2]
    back = c[1:-1] - c[2:]
    big = np.abs(mv) >= JUMP * c[:-2]
    rev = back * np.sign(mv) >= 0.5 * np.abs(mv)
    return np.nonzero(big & rev)[0] + 1


def big_moves(c):
    """Indices t (1..n-1) with |c[t]/c[t-1]-1| >= 10%."""
    c = np.asarray(c, np.float64)
    return np.nonzero(np.abs(c[1:] / c[:-1] - 1.0) >= JUMP)[0] + 1


def nearest_split(r):
    """(nearest simple split ratio, relative distance |r/s - 1|)."""
    d = [abs(r / s - 1.0) for s in SPLIT_SET]
    i = int(np.argmin(d))
    return SPLIT_SET[i], float(d[i])


def jump_features(b, t, h1=None, h4=None):
    """Descriptive features of the close-to-close move into bar t (b: D1 frame). h1/h4: frames or None."""
    o, h, l, c, v = (b[k].to_numpy(np.float64) for k in ("open", "high", "low", "close", "tick_volume"))
    tm = b["time"].to_numpy(np.int64)
    r = c[t] / c[t - 1]
    s, dist = nearest_split(r)
    lo = max(0, t - VOL_WIN)
    pv = v[lo:t]
    med = float(np.median(pv)) if len(pv) >= 5 else np.nan
    vr0 = v[t] / med if med and med > 0 else np.nan
    vr1 = v[t + 1] / med if (t + 1 < len(v) and med and med > 0) else np.nan
    prng = (h[lo:t] - l[lo:t]) / c[lo:t]
    rmed = float(np.median(prng)) if len(prng) >= 5 else np.nan
    rr = ((h[t] - l[t]) / c[t]) / rmed if rmed and rmed > 0 else np.nan
    lr = np.log(r)
    gap = np.log(o[t] / c[t - 1])
    gshare = gap / lr if lr != 0 else np.nan
    intra = float(c[t] / o[t] - 1.0)
    sgn = np.sign(c[t] - c[t - 1])
    nxt = c[t + 1:t + 1 + REV_BARS]
    rev = bool(len(nxt) and np.any((c[t] - nxt) * sgn >= 0.5 * abs(c[t] - c[t - 1])))
    out = dict(time=iso(tm[t]), ratio=r, move_pct=(r - 1) * 100, nearest_split=s, split_dist=dist,
               prev_close=c[t - 1], open=o[t], high=h[t], low=l[t], close=c[t],
               gap_pct=(o[t] / c[t - 1] - 1) * 100, intraday_pct=intra * 100, gap_share_of_move=gshare,
               range_vs_prior20=rr, tickvol_ratio_bar=vr0, tickvol_ratio_next=vr1,
               vol_unusual=int(max([x for x in (vr0, vr1) if x == x] or [0]) >= VOL_UNUSUAL),
               reversed_half_within_5=int(rev), bars_after=len(b) - 1 - t)
    out["pure_gap_ordinary_range"] = int((not rev) and gshare == gshare and gshare >= GAP_SHARE and rr == rr and rr <= RANGE_ORDINARY)
    for name, fr in (("h1", h1), ("h4", h4)):
        step, same = np.nan, np.nan
        if fr is not None and len(fr) > 2:
            ft = fr["time"].to_numpy(np.int64)
            fc = fr["close"].to_numpy(np.float64)
            a, z = np.searchsorted(ft, tm[t]), np.searchsorted(ft, tm[t] + 86400)
            if z > a and a >= 1:
                st = fc[a:z] / fc[a - 1:z - 1]
                j = int(np.argmin(np.abs(np.log(st) - lr)))
                step = float(st[j])
                same = int(abs(step / r - 1.0) <= 0.03)
        out[name + "_step_ratio"] = step
        out[name + "_same_step"] = same
    return out


def classify(f):
    if f["reversed_half_within_5"]:
        return "reverting error"
    pure = f["gap_share_of_move"] == f["gap_share_of_move"] and f["gap_share_of_move"] >= GAP_SHARE
    ordinary = f["range_vs_prior20"] == f["range_vs_prior20"] and f["range_vs_prior20"] <= RANGE_ORDINARY
    if f["split_dist"] <= SPLIT_TOL and pure and ordinary:
        return "split-like gap"
    big_range = (f["range_vs_prior20"] == f["range_vs_prior20"] and f["range_vs_prior20"] > RANGE_ORDINARY) or \
        abs(f["intraday_pct"]) >= 0.3 * abs(f["move_pct"])
    if f["split_dist"] > SPLIT_TOL and big_range and f["vol_unusual"]:
        return "real-move-like"
    return "unclear"


def main():
    t0 = time.time()
    data_hash = dl.data_hash(C.REPO, C.EXPORT)
    g = pd.read_csv(R / "universe_groups.csv")
    g = g[g["track"].isin(["long", "recent"])].sort_values(["group", "symbol"])
    run = {"run_id": "DT-008", "started_utc": runlog.now_utc(), "script": "research/p3_search/scan_price_jumps.py",
           "arguments": [], "data_hash": data_hash, "export_name": C.EXPORT, "cost_model": dl.COST_MODEL,
           "git_commit": None, "status": "running", "outputs": []}
    rdir = MT5 / "runs" / "DT-008"
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")

    # ---------------- part 1: D-051 ----------------
    d051, d051_inst = [], []
    frames = {}                                         # (file_name) -> (n bars, times) for later cut counts (shares only)
    for r in g[g["group"].isin(D051_GROUPS)].itertuples():
        try:
            b = H.load_unit(r.file_name, "D1")
        except Exception:                               # noqa: BLE001
            continue
        c = b["close"].to_numpy(np.float64)
        tm = b["time"].to_numpy(np.int64)
        rev = reverting_jump_bars(c)
        bm = big_moves(c)
        base = dict(symbol=r.symbol, file_name=r.file_name, group=r.group, track=r.track)
        for t in rev:
            d051.append(dict(base, kind="reverting (D-051)", time=iso(tm[t]), ratio=c[t] / c[t - 1], move_pct=(c[t] / c[t - 1] - 1) * 100,
                             next_move_pct=(c[t + 1] / c[t] - 1) * 100, prev_close=c[t - 1], close=c[t], next_close=c[t + 1]))
        rs = set(rev.tolist())
        for t in bm:
            if t not in rs:
                nm = (c[t + 1] / c[t] - 1) * 100 if t + 1 < len(c) else np.nan
                d051.append(dict(base, kind="unreversed move >= 10%", time=iso(tm[t]), ratio=c[t] / c[t - 1], move_pct=(c[t] / c[t - 1] - 1) * 100,
                                 next_move_pct=nm, prev_close=c[t - 1], close=c[t], next_close=c[t + 1] if t + 1 < len(c) else np.nan))
        last = int(rev[-1]) if len(rev) else None
        d051_inst.append(dict(base, bars=len(b), first_bar=iso(tm[0]), reverting_bars=len(rev),
                              last_reverting_bar=iso(tm[last]) if last is not None else "",
                              history_start_under_rule=iso(tm[last + 1]) if last is not None and last + 1 < len(tm) else (iso(tm[0]) if last is None else "none left"),
                              bars_lost=(last + 1) if last is not None else 0,
                              share_lost=((last + 1) / len(b)) if last is not None else 0.0, unreversed_moves_ge10=int(len([t for t in bm if t not in rs]))))
        del b
    d051 = pd.DataFrame(d051)
    d051_inst = pd.DataFrame(d051_inst)
    print("part 1 done", len(d051), round(time.time() - t0), flush=True)

    # ---------------- part 2: shares ----------------
    rows, inst = [], []
    sg = g[g["group"].str.startswith("share_")]
    for r in sg.itertuples():
        try:
            b = H.load_unit(r.file_name, "D1")
        except Exception:                               # noqa: BLE001
            continue
        c = b["close"].to_numpy(np.float64)
        tm = b["time"].to_numpy(np.int64)
        ratio = c[1:] / c[:-1]
        cand = np.nonzero((ratio <= LO) | (ratio >= HI))[0] + 1
        h1 = h4 = None
        if len(cand):
            for tf in ("H1", "H4"):
                try:
                    fr = H.load_unit(r.file_name, tf)
                except Exception:                       # noqa: BLE001
                    fr = None
                if tf == "H1":
                    h1 = fr
                else:
                    h4 = fr
        base = dict(symbol=r.symbol, file_name=r.file_name, group=r.group, track=r.track)
        last_any = last_split = None
        for t in cand:
            f = jump_features(b, int(t), h1, h4)
            f["class"] = classify(f)
            rows.append(dict(base, **f))
            last_any = int(t)
            if f["class"] == "split-like gap":
                last_split = int(t)
        n = len(b)
        inst.append(dict(base, bars=n, first_bar=iso(tm[0]), flagged=len(cand), last_flagged=iso(tm[last_any]) if last_any else "",
                         split_like=int(sum(1 for x in rows[len(rows) - len(cand):] if x["class"] == "split-like gap")) if len(cand) else 0,
                         last_split_like=iso(tm[last_split]) if last_split else "",
                         lost_Ra=(last_split + 1) if last_split else 0, lost_Rb=(last_any + 1) if last_any else 0,
                         cut_Ra=int(tm[last_split]) if last_split else 0, cut_Rb=int(tm[last_any]) if last_any else 0))
        del b, h1, h4
    sh = pd.DataFrame(rows)
    inst = pd.DataFrame(inst)
    print("part 2 done", len(sh), round(time.time() - t0), flush=True)

    # ---------------- part 3: cells and history lost ----------------
    cells = pd.read_csv(MT5 / "research/p3_search/tables/s1_cells.csv", comment="#")
    ug = C.universe_table()
    summ = []

    def S(section, key, value, note=""):
        summ.append(dict(section=section, key=key, value=value, note=note))

    # D-051 cells (D1)
    touched051 = set(d051_inst[d051_inst["reverting_bars"] > 0]["file_name"])
    for tr, grp, d in C.active_groups(ug, "D1"):
        if grp in D051_GROUPS:
            syms = set(d["symbol"])
            d = d[~d["symbol"].apply(lambda s: s.endswith("-24") and s[:-3] in syms)]
            hit = d[d["file_name"].isin(touched051)]
            if len(hit):
                x = d051_inst[d051_inst["file_name"].isin(hit["file_name"])]
                S("d051_cells", "D1|%s|%s" % (tr, grp), len(hit), "touched: " + ";".join("%s(-%d bars, start %s)" % (a, b2, s) for a, b2, s in zip(x["symbol"], x["bars_lost"], x["history_start_under_rule"])))
    S("d051", "instruments_with_reverting_bar", int((d051_inst["reverting_bars"] > 0).sum()), "of %d forex/index/commodity D1 series" % len(d051_inst))
    S("d051", "reverting_bars", int(len(d051[d051["kind"] == "reverting (D-051)"])) if len(d051) else 0)
    S("d051", "unreversed_moves_ge10pct", int(len(d051[d051["kind"] != "reverting (D-051)"])) if len(d051) else 0, "listed for review, no rule")

    # shares: classification
    if len(sh):
        for k, v in sh["class"].value_counts().items():
            S("share_class", k, int(v))
    if len(sh):
        pg = sh[sh["pure_gap_ordinary_range"] == 1]
        S("share_sensitivity", "pure_gap_ordinary_range_unreversed_any_ratio", len(pg), "%d series; ratio not required to be a simple split" % pg["file_name"].nunique())
        for tol in (0.02, 0.03, 0.05):
            x = pg[pg["split_dist"] <= tol]
            S("share_sensitivity", "split_like_if_tolerance_%g" % tol, len(x), "; ".join("%s %s" % (a, b2) for a, b2 in zip(x["symbol"], x["time"])))
        S("share_sensitivity", "flagged_moves_rows", len(sh), "ratio <= 0.70 or >= 1.40; -24 copies counted as separate rows (%d)" % int(sh["symbol"].str.endswith("-24").sum()))
        S("share_sensitivity", "flagged_moves_with_insufficient_prior_bars", int(sh["range_vs_prior20"].isna().sum()), "fewer than 5 bars before: range / volume not assessable (classified unclear unless reverting)")
    if len(d051):
        for k, v in d051[d051["kind"] != "reverting (D-051)"].groupby("group").size().items():
            S("d051_unreversed_by_group", k, int(v))
    S("share_series", "scanned_series", len(inst))
    S("share_series", "series_with_flagged_move", int((inst["flagged"] > 0).sum()))
    S("share_series", "series_with_split_like", int((inst["last_split_like"] != "").sum()))
    plain = inst[~inst["symbol"].str.endswith("-24")]
    S("share_series", "plain_series_with_split_like", int((plain["last_split_like"] != "").sum()), "of %d plain series" % len(plain))
    tot = int(inst["bars"].sum())
    for rule, col in (("R-a", "lost_Ra"), ("R-b", "lost_Rb")):
        lost = int(inst[col].sum())
        S("history_lost", rule + "_bars_lost_all_share_D1", lost, "of %d bars = %.2f%%" % (tot, 100 * lost / tot))
        S("history_lost", rule + "_instruments_cut", int((inst[col] > 0).sum()))
        left = inst["bars"] - inst[col]
        S("history_lost", rule + "_instruments_below_50_bars_left", int((left < 50).sum()))
        S("history_lost", rule + "_median_share_lost_of_cut_instruments", float((inst[col] / inst["bars"])[inst[col] > 0].median()) if (inst[col] > 0).any() else 0.0)
        for (tr, grp), x in inst.groupby(["track", "group"]):
            S("history_lost_by_group_D1", "%s|%s|%s" % (rule, tr, grp), int(x[col].sum()),
              "of %d bars = %.2f%%; instruments cut %d of %d; below 50 left %d" % (x["bars"].sum(), 100 * x[col].sum() / x["bars"].sum(), (x[col] > 0).sum(), len(x), ((x["bars"] - x[col]) < 50).sum()))
    # stage-1 cells with shares: touched and bars lost (H4 from the cut times)
    cellrows = []
    for _, cr in cells[cells["group"].str.startswith("share_")].iterrows():
        tf, tr, grp = cr["tf"], cr["track"], cr["group"]
        d = dict((a, b2) for a, b2 in C.active_groups(ug, tf) and [((t_, g_), d_) for t_, g_, d_ in C.active_groups(ug, tf)]).get((tr, grp))
        if d is None:
            continue
        syms = set(d["symbol"])
        d = d[~d["symbol"].apply(lambda s: s.endswith("-24") and s[:-3] in syms)]
        m = inst[inst["file_name"].isin(d["file_name"])]
        lost = {"R-a": 0, "R-b": 0}
        nhit = {"R-a": 0, "R-b": 0}
        left_inst = {"R-a": 0, "R-b": 0}
        for r in m.itertuples():
            for rule, cut in (("R-a", r.cut_Ra), ("R-b", r.cut_Rb)):
                if cut:
                    nhit[rule] += 1
                    if tf == "D1":
                        lost[rule] += int(r.lost_Ra if rule == "R-a" else r.lost_Rb)
                    else:
                        try:
                            fr = H.load_unit(r.file_name, tf)
                        except Exception:               # noqa: BLE001
                            continue
                        lost[rule] += int((fr["time"].to_numpy(np.int64) <= cut).sum())
                        del fr
        names_a = ";".join(m[m["cut_Ra"] > 0]["symbol"])
        names_b = ";".join(m[m["cut_Rb"] > 0]["symbol"])
        cellrows.append(dict(tf=tf, track=tr, group=grp, split_like_instruments=names_a, flagged_instruments=names_b, n_instruments=int(cr["n_instruments"]), n_bars=int(cr["n_bars"]),
                             instruments_with_split_like=nhit["R-a"], bars_lost_Ra=lost["R-a"], share_lost_Ra=lost["R-a"] / cr["n_bars"],
                             instruments_with_flagged=nhit["R-b"], bars_lost_Rb=lost["R-b"], share_lost_Rb=lost["R-b"] / cr["n_bars"]))
    cellrows = pd.DataFrame(cellrows)
    for r in cellrows.itertuples():
        S("share_cells", "%s|%s|%s" % (r.tf, r.track, r.group), r.instruments_with_split_like,
          "n=%d bars=%d; R-a: %d instr, %d bars lost (%.1f%%); R-b: %d instr, %d bars lost (%.1f%%)" % (
              r.n_instruments, r.n_bars, r.instruments_with_split_like, r.bars_lost_Ra, 100 * r.share_lost_Ra,
              r.instruments_with_flagged, r.bars_lost_Rb, 100 * r.share_lost_Rb))
    summary = pd.DataFrame(summ)
    d051_all = pd.concat([d051.assign(table="event"), d051_inst.assign(table="instrument_summary")], ignore_index=True) if len(d051) else d051_inst
    d051_all.to_csv(R / "price_jumps_d051.csv", index=False, float_format="%.6g")
    sh.to_csv(R / "price_jumps_shares.csv", index=False, float_format="%.6g")
    inst.to_csv(R / "price_jumps_share_instruments.csv", index=False, float_format="%.6g")
    cellrows.to_csv(R / "price_jumps_share_cells.csv", index=False, float_format="%.6g")
    summary.to_csv(R / "price_jumps_summary.csv", index=False)
    run.update(status="ok", finished_utc=runlog.now_utc(),
               outputs=[str(R / n) for n in ("price_jumps_d051.csv", "price_jumps_shares.csv", "price_jumps_share_instruments.csv", "price_jumps_share_cells.csv", "price_jumps_summary.csv", "price_jumps.md")],
               notes={"date_range": "discovery (long track to 2018-12-31, recent track to 2021-12-31), history start D-034, D-046 on; nothing from 2025-12-01",
                      "wall_seconds": round(time.time() - t0), "scan_only": True})
    (rdir / "run.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    print(summary.to_string())


if __name__ == "__main__":
    main()
