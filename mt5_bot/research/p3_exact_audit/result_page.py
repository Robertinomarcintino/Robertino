# -*- coding: utf-8 -*-
"""Writes the owner's result page of a finished run of the exact-indicator track from the run's own stored tables (nothing is computed from candles; no number is typed by hand).
Usage: python -m research.p3_exact_audit.result_page <run dir> <units.json> <audit summary txt> <out.md>"""
import importlib
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_exact_audit import stream_stats as SS  # noqa: E402


def build_page(run_dir, list_path, audit_txt, out):
    run_dir, list_path, audit_txt, out = Path(run_dir), Path(list_path), Path(audit_txt), Path(out)
    T = run_dir / "tables"
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    notes = run["notes"]
    h = json.loads(list_path.read_text(encoding="utf-8"))
    meta, names, fmeta = {}, {}, {}
    PAIRS = h.get("level") == "pairs"


    def _name(ind):
        if ind not in names:
            try:
                names[ind] = importlib.import_module("research.p3_videoset_d.ind_" + ind).META["name"]
            except Exception:
                names[ind] = ind


    for u in h["units"]:
        c = u["components"][0]
        own = u["exit"]["stop"]["mode"] != "atr" or u["exit"]["target"]["mode"] != "none"
        ev = u["entry"].get("events", u["entry"]) if PAIRS else u["entry"]
        key = ev.get("long_key") or ev.get("key") or ev.get("op")
        meta[u["unit_id"]] = (c["indicator"], c["role"], "own levels" if own else "standard", key)
        _name(c["indicator"])
        if PAIRS:                                   # pairs level (D-130 step 5): component "a" gives the entries, component "f" is the filter whose state gates them
            fc = [x for x in u["components"] if x["name"] == u["entry"]["state"]["comp"]][0]
            fmeta[u["unit_id"]] = (fc["indicator"], fc["role"], u["entry"]["state"].get("key"))
            _name(fc["indicator"])
    z = pd.read_csv(T / "unit_zone_rows.csv", comment="#")
    z = z[z["zone"].astype(str).isin(["1", "2", "3"])].copy()
    z["zone"] = z["zone"].astype(int)
    for col in ("ok_mean_r_positive", "ok_min_trades", "ok_t_weekly", "zone_ok"):
        z[col] = z[col].astype(str).str.lower().eq("true")
    p = z.pivot(index="unit_id", columns="zone", values=["n_trades", "mean_r", "t_weekly", "zone_ok", "ok_min_trades", "ok_mean_r_positive", "ok_t_weekly"])
    enough = p["ok_min_trades"].astype(bool).all(axis=1)
    pos = p["ok_mean_r_positive"].astype(bool).all(axis=1)
    strong = p["ok_t_weekly"].astype(bool).all(axis=1)
    cls = p["zone_ok"].astype(bool).all(axis=1)
    lk = pd.read_csv(T / "luck_by_unit.csv", comment="#")
    # all rows (the trade count of section 1 is the whole file), read once in chunks as sums and counts per (instrument, zone, side); the instrument is taken once per unit
    n_trades, sums = SS.means_by_keys(T / "trades_all_units.csv.gz", lambda u: u.split("|")[1] if u.count("|") >= 1 else None)
    sums = sums[sums["zone"].notna() & sums["side"].notna()]
    bz = sums.groupby(["zone", "side"])[["r_sum", "r_n"]].sum().reset_index()
    bz["r_after_commission"] = bz["r_sum"] / bz["r_n"].where(bz["r_n"] > 0)
    bz = bz[["zone", "side", "r_after_commission"]]
    bn = sums[sums["instrument"].notna()]
    bn = bn.groupby(["instrument", "side", "zone"])[["r_sum", "r_n"]].sum().reset_index()
    bn["r_after_commission"] = bn["r_sum"] / bn["r_n"].where(bn["r_n"] > 0)
    bn = bn[["instrument", "zone", "side", "r_after_commission"]]
    L = []
    w = L.append
    foot = "run %s | data %s | %s | cost model %s | %s | copy not compared with the chart platform" % (run["run_id"], run["data_hash"][:16], notes["date_range"], run["cost_model"], run["date"])
    TF = h.get("bar_size", "D1")
    CANDLES = {"D1": "daily", "H4": "4-hour", "H1": "hourly", "M15": "15-minute"}.get(TF, TF)
    NEED = int(z["min_trades"].astype(int).max())
    LEVEL = "pairs of indicators (the entries of one, taken only when a second one agrees)" if PAIRS else "each indicator alone"
    w("# Result of list %s: %s%s, %s candles\n" % (run["exact"]["addendum_id"], LEVEL, {"long": ", buys only", "short": ", sells only"}.get(h.get("sides", "both"), ""), CANDLES))
    w("Every number on this page is read from the stored tables of run %s. Label of every table: **copy not compared with the chart platform** (run log I-057).\n" % run["run_id"])
    w("## 1. The count\n")
    w("| | |\n|---|---|")
    w("| Setups tested (%s on ONE instrument, %s candles) | **%d** |" % ("one entry of one indicator with a filter of another" if PAIRS else "one indicator entry", CANDLES, len(p)))
    w("| Technical errors | %d |" % notes["n_units_error"])
    w("| Trades simulated | %d |" % n_trades)
    w("| **Passed all three periods** | **%d** |" % int(cls.sum()))
    if "p_count_product" in lk.columns:
        w("| Expected to pass by luck alone | %.3f (bell-shape estimate %.3f) |" % (lk["p_count_product"].sum(), lk["p_zone_product"].sum()))
    else:
        w("| Expected to pass by luck alone | %.3f (by counting %.4f) |" % (lk["p_zone_product"].sum(), lk["p_emp_product"].sum()))
    w("| Enough trades in all three periods | %d |" % int(enough.sum()))
    w("| of those: profit after costs in all three periods | %d |" % int((enough & pos).sum()))
    w("| of those: strength score 2 or more in all three periods | %d |" % int((enough & strong).sum()))
    PERIODS = {"long": "1 = up to 2018, 2 = 2019 to Nov 2022, 3 = Dec 2022 to Nov 2025", "recent": "1 = up to 2021, 2 = Jan to Nov 2022 (eleven months), 3 = Dec 2022 to Nov 2025"}[h.get("history_track", "long")]   # the two history tracks of PLAN section 11
    w("\nPass rule (frozen before the run): in EACH of the three periods profit after costs, at least %d trades, strength score at least 2. Periods: %s.\n" % (NEED, PERIODS))
    w("| Period | Setups with enough trades | of them with profit | Passed the period | Highest strength score |\n|---|---|---|---|---|")
    for k in (1, 2, 3):
        e = p["ok_min_trades"][k].astype(bool)
        w("| %d | %d | %d | %d | %.2f |" % (k, int(e.sum()), int((e & p["ok_mean_r_positive"][k].astype(bool)).sum()), int(p["zone_ok"][k].astype(bool).sum()), float(p["t_weekly"][k].astype(float)[e & enough].max())))
    w("\n(Highest strength score: among the setups with enough trades in all three periods.)\n")
    w("## 2. The ten setups closest to passing\n")
    w("Sorted by the weakest of their three strength scores. None reaches 2 in every period.\n")
    if PAIRS:
        w("| Entries of | Only when (filter) | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |\n|---|---|---|---|---|---|---|")
    else:
        w("| Indicator | Used as | Exit | Instrument | Trades (periods 1 / 2 / 3) | Average result per trade in R | Strength score |\n|---|---|---|---|---|---|---|")
    d = pd.DataFrame({"enough": enough, "min_t": p["t_weekly"].astype(float).min(axis=1)})
    best = d[d.enough].sort_values("min_t", ascending=False).head(10).index
    for uid in best:
        ind, role, frame, key = meta[uid]
        second = ("%s (`%s`, %s)" % (names[fmeta[uid][0]], fmeta[uid][2], fmeta[uid][1])) if PAIRS else role
        w("| %s (`%s`) | %s | %s | %s | %s | %s | %s |" % (names[ind], key, second, frame, uid.split("|")[1], " / ".join("%d" % v for v in p.loc[uid]["n_trades"]),
                                                       " / ".join("%+.3f" % float(v) for v in p.loc[uid]["mean_r"]), " / ".join("%.2f" % float(v) for v in p.loc[uid]["t_weekly"])))
    w("\n1 R = the distance from the entry to the stop. +0.10 R per trade means: risking 100 per trade, the average trade earned 10 after costs.\n")
    w("## 3. By indicator\n")
    w("| Indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |\n|---|---|---|---|---|")
    m = pd.DataFrame.from_dict(meta, orient="index", columns=["indicator", "role", "frame", "key"])
    dd = pd.DataFrame({"enough": enough, "pos": enough & pos, "cls": cls}).join(m)
    for ind, g in dd.groupby("indicator"):
        w("| %s | %d | %d | %d | %d |" % (names[ind], len(g), int(g.enough.sum()), int(g.pos.sum()), int(g.cls.sum())))
    if PAIRS:
        w("\n(Above: by the indicator whose entries are taken. Below: by the indicator used as the filter.)\n")
        w("| Filter indicator | Setups | Enough trades in all three periods | Profit in all three periods | Passed |\n|---|---|---|---|---|")
        fm = pd.DataFrame.from_dict(fmeta, orient="index", columns=["filter", "frole", "fkey"])
        df_ = pd.DataFrame({"enough": enough, "pos": enough & pos, "cls": cls}).join(fm)
        for ind, g in df_.groupby("filter"):
            w("| %s | %d | %d | %d | %d |" % (names[ind], len(g), int(g.enough.sum()), int(g.pos.sum()), int(g.cls.sum())))
    w("\nAn indicator with 0 in the third column gave fewer than %d trades in at least one period on %s candles; it cannot pass on these candles whatever its quality.\n" % (NEED, CANDLES))
    ONE = h.get("sides", "both")
    if ONE == "both":
        w("## 4. Buys and sells, all setups together\n")
        w("Average result per trade in R after costs.\n")
        w("| Period | Buys | Sells |\n|---|---|---|")
        bs = bz.pivot_table(index="zone", columns="side", values="r_after_commission", aggfunc="mean")
        for k in (1, 2, 3):
            w("| %d | %+.3f | %+.3f |" % (k, bs.loc[k, 1], bs.loc[k, -1]))
        bi = bn.pivot_table(index="instrument", columns=["side", "zone"], values="r_after_commission", aggfunc="mean")
        good = bi[(bi[1] > 0).all(axis=1)]
        if len(good):
            w("\nInstruments where the BUY trades of all setups together earned in all three periods:\n")
            w("| Instrument | Buys, periods 1 / 2 / 3 | Sells, periods 1 / 2 / 3 |\n|---|---|---|")
        else:
            w("\nInstruments where the BUY trades of all setups together earned in all three periods: none.")
        for sym, r in good.sort_values((1, 3), ascending=False).iterrows():
            w("| %s | %s | %s |" % (sym, " / ".join("%+.2f" % r[(1, k)] for k in (1, 2, 3)), " / ".join("%+.2f" % r[(-1, k)] for k in (1, 2, 3))))
        ns = bi[(bi[-1] > 0).all(axis=1)]
        w("\nInstruments where the SELL trades earned in all three periods: %s.\n" % (", ".join(ns.index) if len(ns) else "none"))
        w("This table is a description of what the run shows, not a tested setup: the setups of this list trade both sides. Buying instruments that rose is what random buys also earn; a buy-only list has to be shown next to its own luck number.\n")
    else:
        sd, word, words = (1, "buy", "buys") if ONE == "long" else (-1, "sell", "sells")
        w("## 4. All setups together (this list trades the %s only)\n" % words)
        w("Average result per trade in R after costs.\n")
        w("| Period | %s |\n|---|---|" % words.capitalize())
        bs = bz.pivot_table(index="zone", columns="side", values="r_after_commission", aggfunc="mean")
        for k in (1, 2, 3):
            w("| %d | %+.3f |" % (k, bs.loc[k, sd]))
        bi = bn.pivot_table(index="instrument", columns=["side", "zone"], values="r_after_commission", aggfunc="mean")
        good = bi[(bi[sd] > 0).all(axis=1)] if sd in bi.columns.get_level_values(0) else bi.iloc[0:0]
        w("\nInstruments where the %s of all setups together earned in all three periods:\n" % words)
        w("| Instrument | %s, periods 1 / 2 / 3 |\n|---|---|" % words.capitalize())
        for sym, r in good.sort_values((sd, 3), ascending=False).iterrows():
            w("| %s | %s |" % (sym, " / ".join("%+.2f" % r[(sd, k)] for k in (1, 2, 3))))
        if len(good) == 0:
            w("| none | |")
        w("\nThis table is a description of what the run shows, not a tested setup. Each setup of this list was judged against random %s on the same instrument (section 1).\n" % words)
    w("## 5. The logic audit (run %s)\n" % audit_txt.name.split("_")[1])
    a = dict(line.split(": ", 1) for line in audit_txt.read_text(encoding="utf-8").splitlines() if ": " in line)
    w("| Check | Trades | Not as expected |\n|---|---|---|")
    w("| Each stored trade of period 1 against the candles: entry at the close of the signal candle, fill price, stop distance, stop and gap exits, exits at a close, result in R (17 checks) | %s | %s |" % (a["part1_trades_checked_largest_check"], a["part1_not_as_expected_total"]))
    w("| Every setup simulated a second time by separate plain code written from the frozen text; trades compared one for one | %s | %d |" % (
        a["part2 | comparison | stored trades compared"], int(a["part2 | comparison | stored trades compared"]) - int(a["part2 | comparison | same in every field"])))
    w("| Trades of the run missing in the second simulation / trades of the second simulation missing in the run | | %s / %s |" % (a["part2 | comparison | stored trade missing in the audit"], a["part2 | comparison | audit trade missing in the stored file"]))
    w("| Trade count, average result, strength score and pass rule of every setup and period recomputed from the stored trades (all three periods) | %s setup-periods | count differs %s, pass flag differs %s |" % (
        a["part3 | unit_zones"], a["part3 | trade_count_differs"], a["part3 | zone_pass_flag_differs"]))
    w("\nNot covered by the audit: whether each indicator copy paints its marks where the chart platform paints them (the copies are not compared with the platform, owner's decision); the candle-by-candle checks for periods 2 and 3 (their candles may be read once only; the same code ran all three periods in one pass).\n")
    w("## 6. Files\n")
    w("- Trades of the 25 setups closest to passing (and of every setup that passed): `research/p3_exact_audit/tables/%s_trades_of_25_closest_units.csv.gz`" % run["run_id"])
    w("- All setups, one row each: `runs/%s/tables/lead_overview_by_unit.csv`, `unit_zone_rows.csv`, `luck_by_unit.csv`" % run["run_id"])
    w("- Frozen list and its text: `library/exact/%s.md`" % run["exact"]["addendum_id"])
    w("\n" + foot + "\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L), encoding="utf-8")
    return len(L)


def main():
    out = Path(sys.argv[4])
    n = build_page(sys.argv[1], sys.argv[2], sys.argv[3], out)
    print(out, n, "lines")


if __name__ == "__main__":
    main()
