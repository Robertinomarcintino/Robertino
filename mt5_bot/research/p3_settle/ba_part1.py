# -*- coding: utf-8 -*-
"""s3ba part 1, the description (a) - (d) of addendum 20 (not counted; part A first, then part B). Readings [31] - [34] of readings_3ba.txt.
Every function returns tables (pandas DataFrames); nothing is written here. part1_tables() gives {"A": {name: table}, "B": {name: table}}.
(a) check of the window; (b) moves after P in the direction of its colour; (c) largest moves without any stop; (d) cost of one round trip."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_settle import ba_lib as BL
from research.p3_settle import part1lib as P1S          # moments(): n, share that follows, mean, std, simple t

LEG_MINUTES = (5, 15, 30, 60)
LEGS = ("m5", "m15", "m30", "m60", "to_session_last_close", "to_next_session_last_close")
RV_CLASSES = ("2-4", "4-8", ">=8")
BODY_CLASSES = ("<0.05D", "0.05-0.15D", ">=0.15D", "no_D")
SETS = ("G2", "G4")


def _hhmm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def _first_bar_dates(d: BL.BaData, st: pd.DataFrame) -> pd.DataFrame:
    s = st.copy()
    ts = d.t[s["S"].to_numpy()]
    dt = pd.to_datetime(ts, unit="s")
    s["sdate_year"], s["sdate_month"] = dt.year, dt.month
    s["spart"] = np.where(ts < BL.BOUNDARY, "A", "B")
    return s


# ------------------------------------------------------------------------------------------ (a) check of the window
def window_tables(d: BL.BaData, st: pd.DataFrame, part: str) -> dict:
    """(a): share of the valid sessions (>= 300 bars) with a bar between 18:30 and 20:10 whose busiest such bar lies inside the session's window; by year, by month of the year,
    by window kind; and the minute of P (counts, with the G2 / G4 counts)."""
    s = _first_bar_dates(d, st)
    s = s[(s["spart"] == part) & (s["status"] != "short") & (s["busiest_min"] >= 0)].copy()
    lo_hi = [BL.window_of(int(fm)) for fm in s["first_min"]]
    s["inside"] = [(lo <= bm <= hi) for bm, (_k, lo, hi) in zip(s["busiest_min"], lo_hi)]
    out = {}
    for name, col in (("year", "sdate_year"), ("month_of_year", "sdate_month")):
        rows = []
        for kind in ("all", "early", "late"):
            b = s if kind == "all" else s[s["kind"] == kind]
            for v, g in b.groupby(col):
                rows.append({"part": part, "window_kind": kind, col.replace("sdate_", ""): int(v), "sessions": len(g), "busiest_inside_window": int(g["inside"].sum()), "share_inside": float(g["inside"].mean())})
            rows.append({"part": part, "window_kind": kind, col.replace("sdate_", ""): "all", "sessions": len(b), "busiest_inside_window": int(b["inside"].sum()),
                         "share_inside": float(b["inside"].mean()) if len(b) else np.nan})
        out["a_window_check_by_" + name] = pd.DataFrame(rows)
    p = st.copy()
    p["spart"] = np.where(p["t_p"] < BL.BOUNDARY, "A", "B")
    p = p[(p["p"] >= 0) & (p["spart"] == part)]
    rows = []
    for kind in ("early", "late"):
        b = p[p["kind"] == kind]
        mins = (d.t[b["p"].to_numpy()] % 86400) // 60
        for m in sorted(set(mins.tolist())):
            sel = (mins == m)
            rows.append({"part": part, "window_kind": kind, "minute_of_P": _hhmm(int(m)), "sessions": int(sel.sum()), "G2": int(b["g2"].to_numpy()[sel].sum()), "G4": int(b["g4"].to_numpy()[sel].sum())})
    out["a_minute_of_P"] = pd.DataFrame(rows)
    return out


# ------------------------------------------------------------------------------------------ (b) the moves after P
def _leg_prices(d: BL.BaData, st: pd.DataFrame) -> pd.DataFrame:
    """per session with a colour and RV >= 2: signed moves (colour x (later close - close of P)) in price, for the six legs; nan where the bar does not exist (no interpolation) [32]."""
    s = st[st["g2"]].copy()
    p = s["p"].to_numpy()
    side = s["colour"].to_numpy()
    cp = d.c[p]
    cols = {}
    for k in LEG_MINUTES:
        want = d.t[p] + 60 * k
        pos = np.searchsorted(d.t, want)
        ok = (pos < len(d.t))
        ok[ok] = d.t[pos[ok]] == want[ok]
        cols["m%d" % k] = np.where(ok, side * (d.c[np.minimum(pos, len(d.t) - 1)] - cp), np.nan)
    cols["to_session_last_close"] = side * (d.c[s["E"].to_numpy()] - cp)
    nE = s["nE"].to_numpy()
    cols["to_next_session_last_close"] = np.where(nE >= 0, side * (d.c[np.maximum(nE, 0)] - cp), np.nan)
    s = s.assign(c_p=cp, side=side, body=np.abs(d.c[p] - d.o[p]), **{"mv_" + k: v for k, v in cols.items()})
    D = s["D"].to_numpy(float)
    s["body_D"] = np.where(np.isfinite(D) & (D > 0), s["body"] / D, np.nan)
    s["rv_class"] = np.select([s["rv"] < 4, s["rv"] < 8], ["2-4", "4-8"], default=">=8")
    bd = s["body_D"].to_numpy()
    s["body_class"] = np.select([np.isnan(bd), bd < 0.05, bd < 0.15], ["no_D", "<0.05D", "0.05-0.15D"], default=">=0.15D")
    return s


def _moments_row(x_pct, x_D) -> dict:
    a, b = P1S.moments(x_pct), P1S.moments(x_D)
    return {"n": a["n"], "share_follow": a["share_follow"], "mean_pct": a["mean_D"], "t_pct": a["t"], "n_D": b["n"], "mean_D": b["mean_D"], "t_D": b["t"]}


def moves_table(d: BL.BaData, st: pd.DataFrame, part: str) -> pd.DataFrame:
    """(b): per spike set (G2 = RV >= 2, G4 = RV >= 4), per group (all, year, side, RV class, body class) and leg: n, number missing, share that follows, mean in percent of price with its t,
    mean in D with its t. Bid to bid, no costs."""
    s = _leg_prices(d, st)
    s = s[s["part"] == part]
    rows = []
    for setname in SETS:
        b = s if setname == "G2" else s[s["g4"]]
        groups = [("all", "all", b)]
        groups += [("year", str(y), g) for y, g in b.groupby("year")]
        groups += [("side", "buy", b[b["side"] > 0]), ("side", "sell", b[b["side"] < 0])]
        groups += [("rv_class", k, b[b["rv_class"] == k]) for k in RV_CLASSES]
        groups += [("body_class", k, b[b["body_class"] == k]) for k in BODY_CLASSES]
        for by, val, g in groups:
            for leg in LEGS:
                mv = g["mv_" + leg].to_numpy(float)
                pct = mv / g["c_p"].to_numpy(float) * 100.0
                dd = mv / g["D"].to_numpy(float)
                dd = np.where(np.isfinite(g["D"].to_numpy(float)) & (g["D"].to_numpy(float) > 0), dd, np.nan)
                r = {"part": part, "set": setname, "by": by, "value": val, "leg": leg, "sessions": len(g), "missing": int(np.isnan(mv).sum())}
                r.update(_moments_row(pct, dd))
                rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------ (c), (d) from the engine
def baseline_trades(d, st, sx) -> dict:
    """the colour trades with no stop, no structure exit, no zone exit (SN, X0, Z0) for G2 / G4 and H1 / H2, net pass with the zero-cost pass beside it."""
    return {(g, h): BL.simulate_pair(d, st, sx, BL.Defn(g, "SN", "X0", "Z0", h)) for g in BL.GS for h in BL.HS}


def _q(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return [float(v) for v in np.percentile(x, [25, 50, 75])] if len(x) else [np.nan] * 3


def extremes_table(base: dict, part: str) -> pd.DataFrame:
    """(c): the largest move against and for the trade, from the fill, until H1 and until H2 (no stop, nothing else ends the trade), quartiles in percent, and the share of trades
    in which 2.2% against is reached."""
    rows = []
    for (g, h), f in base.items():
        f = f[f["part"] == part]
        for side_name, m in (("both", np.ones(len(f), bool)), ("buy", (f["side"] > 0).to_numpy()), ("sell", (f["side"] < 0).to_numpy())):
            b = f[m]
            qa, qf = _q(b["mae_pct"]), _q(b["mfe_pct"])
            rows.append({"part": part, "set": "G%d" % g, "horizon": h, "side": side_name, "n": len(b), "against_q25_pct": qa[0], "against_median_pct": qa[1], "against_q75_pct": qa[2],
                         "for_q25_pct": qf[0], "for_median_pct": qf[1], "for_q75_pct": qf[2],
                         "share_against_reaches_2.2pct": float((b["mae_pct"] >= 100.0 * BL.STOP_FRAC).mean()) if len(b) else np.nan})
    return pd.DataFrame(rows)


def cost_table(base: dict, part: str) -> pd.DataFrame:
    """(d): the cost of one round trip (spread + commission; financing beside it) of the SN X0 Z0 colour trades: in percent of the fill, in D and in R (1 R = 2.2% of the fill)."""
    rows = []
    for (g, h), f in base.items():
        f = f[f["part"] == part]
        rt = f["spread_cost"] + f["comm_cost"]
        Dv = f["D"].astype(float)
        Dv = Dv.where(np.isfinite(Dv) & (Dv > 0))
        series = {"round_trip_pct": rt / f["fill"] * 100.0, "round_trip_D": rt / Dv, "round_trip_R": rt / f["one_R"],
                  "financing_pct": f["fin_cost"] / f["fill"] * 100.0, "financing_D": f["fin_cost"] / Dv, "financing_R": f["fin_cost"] / f["one_R"],
                  "spread_only_pct": f["spread_cost"] / f["fill"] * 100.0}
        row = {"part": part, "set": "G%d" % g, "horizon": h, "n": len(f)}
        for k, x in series.items():
            row["mean_" + k] = float(x.mean()) if len(f) else np.nan
            row["median_" + k] = float(x.median()) if len(f) else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def part1_tables(d: BL.BaData, st: pd.DataFrame, sx: BL.Structure) -> dict:
    """{"A": {...}, "B": {...}}: every table of part 1 for part A and part B apart (A is built and should be written first)."""
    base = baseline_trades(d, st, sx)
    out = {}
    for part in ("A", "B"):
        t = {}
        t.update(window_tables(d, st, part))
        t["b_moves_after_P"] = moves_table(d, st, part)
        t["c_largest_moves_no_stop"] = extremes_table(base, part)
        t["d_round_trip_cost"] = cost_table(base, part)
        out[part] = t
    return out
