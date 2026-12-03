# -*- coding: utf-8 -*-
"""findings.md of the M15 work (programme v1.15 s3k): every number is read from the run tables (lib_*, orb_*, fill_*)."""
from __future__ import annotations

import argparse
import gzip
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))


def rd(p: Path):
    op = gzip.open if p.suffix == ".gz" else open
    with op(p, "rt", encoding="utf-8") as f:
        head = f.readline().strip().lstrip("# ")
    return pd.read_csv(p, comment="#"), head


def f3(x):
    return "n/a" if x is None or not np.isfinite(x) else "%.3f" % x


def f2(x):
    return "n/a" if x is None or not np.isfinite(x) else "%.2f" % x


def pc(x):
    return "n/a" if x is None or not np.isfinite(x) else "%.1f%%" % (100 * x)


def md(df, fmt=None):
    fmt = fmt or {}
    cols = list(df.columns)
    L = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        L.append("| " + " | ".join((fmt[c](v) if c in fmt else str(v)) for c, v in zip(cols, r)) + " |")
    return "\n".join(L)


def wmean(d, col, w):
    ww = d[w].fillna(0)
    return float((d[col].fillna(0) * ww).sum() / ww.sum()) if ww.sum() > 0 else float("nan")


def pooled(d: pd.DataFrame, keys: list) -> pd.DataFrame:
    rows = []
    for k, g in d.groupby(keys, sort=True):
        k = k if isinstance(k, tuple) else (k,)
        nA, nB = g["n_A"].fillna(0).sum(), g["n_B"].fillna(0).sum()
        rows.append({**dict(zip(keys, k)), "defs": len(g), "trades A": int(nA), "trades B": int(nB),
                     "win A": wmean(g, "win_rate_A", "n_A"), "win B": wmean(g, "win_rate_B", "n_B"),
                     "net A": wmean(g, "mean_r_A", "n_A"), "net B": wmean(g, "mean_r_B", "n_B"),
                     "zero A": wmean(g, "mean_r_A_zero", "n_A_zero"), "zero B": wmean(g, "mean_r_B_zero", "n_B_zero")})
    return pd.DataFrame(rows)


FMT = {"win A": pc, "win B": pc, "net A": f3, "net B": f3, "zero A": f3, "zero B": f3}


def counts_block(c: pd.DataFrame, title: str) -> list:
    r = c[c["scope"] == "all"].iloc[0]
    return ["%s: tested %d definition x cell, passed part A %d, survivors %d; expected by chance %.2f passing part A and %.3f surviving "
            "(the stage-3 yardstick: %.4f%% and %.5f%% of the tested definitions)." % (
                title, r["tested"], r["passed_A"], r["survivors"], r["expected_passed_A_by_chance"], r["expected_survivors_by_chance"],
                100 * r["expected_passed_A_by_chance"] / r["tested"], 100 * r["expected_survivors_by_chance"] / r["tested"])]


DECISIONS = [
    "Universe: instruments within the 15% M15 cost rule (`reports/cost_map_m15.csv`, affordable_M15 = yes) with M15 history in discovery by the Data module's loader (history rule and D-046 on); cells with at least 5 such instruments (long:fx_major_minor 9, long:fx_cross 5, long:index 5). HK50 is in the index cell for part 1 and left out of part 2.",
    "The D-035 entry-hour spread test is applied to every M15 bar by its hour of the week (the H1 rule on M15 bars); the hour's spread is charged. An entry bar in a failing hour is not taken.",
    "The stage-3 and stage-3f signal modules are called with the timeframe label H1 on M15 bars (their step table has no M15); `trend_ok` is replaced by the H1 trend. An H1 bar is used for an M15 bar only if it ends at or before that M15 bar's start (the most conservative reading of 'completed before the signal bar'); trend = close above the EMA20 of H1 closes and the EMA rising (the engine's 5-bar slope); short is the mirror. The session filter (09:00-18:59) is read from the hour of the next bar's open, as on H1.",
    "S7, S8 and S10 are written for H1; on M15 they run as written by bar counts (VWAP from the first bar of the server day, the sixth bar of the day is the sixth M15 bar; the break of more than 6 hours); S10 only in the index cell. Bar counts of all setups and exits are unchanged (64 bars = 16 hours).",
    "Part 2: the range bars must be consecutive M15 bars from T (a day with a missing bar has no range); A is ATR(20) at the bar where the order is placed (breakout: last range bar; failed breakout: the confirming bar); the trend flag is that bar's. Breakout stop orders at range high + 0.1 A and range low - 0.1 A valid 16 bars, stop at the other side of the range, floor 0.5 A and skip beyond 4 A as in s3f.",
    "Failed breakout: every pattern of a bar closing beyond the range within 16 bars and the first close back inside [low, high] within the next 4 bars is a candidate; the first candidate of the day that survives the filter is the trade (one per session and day). Stop: extreme since the range ended +/- 0.25 A.",
    "Exit ED closes at the open of the first bar at or after 22:45 of the same server day (the 22:45 bar when it exists; a short pays the ask), at the close of the last bar of the day when there is none. An entry in the last bar before that exit, or later, is not a trade. E1 positions may run into the next day and then block that day's orders (one position per definition).",
    "The order loop of part 2 is the stage-3f loop copied with one added limit (the last bar a position may use); a test shows identical trades to the original loop when the limit does not bind.",
    "The zero-cost pass inside each counted run uses the same signals with spread 0 and commission 0; zero spread changes which orders fill and which stops are hit, so trade counts differ and pooled zero-cost figures are weighted by their own trade counts. It is not counted.",
    "Part A / B by the rule of s3a on the cell's M15 bars; thresholds unchanged. The index cell's rule gives a boundary of 2018-05-01 (index M15 data start in 2017 and discovery ends in 2018), so index part B is eight months.",
    "Random benchmark for part-A passers: the stage-3f routine (500 sets, market entries at random eligible bars with the definition's own stop distances and exit). It does not support exit ED; no part-A passer used ED.",
    "Part 3: the same H1 orders (same A, stops, rows) are placed at the close of the last M15 bar of the signal hour and run on M15 bars; trails of EC and E3 are H1 quantities made effective at the last M15 bar of the completing H1 bar; time limits are 4 times the H1 counts (a time exit can differ by up to 3 M15 bars); E2's break-even test and the targets are evaluated on M15 bars in the resolved run. Rows need M15 bars for the signal hour and the order's life.",
    "Financing is not charged in screening (I-018); any survivor still needs the event simulator with financing.",
]


def build(out: Path) -> str:
    t = out / "tables"
    L = ["# M15: library, opening range, fill-bar check (programme v1.15 s3k)", ""]
    foots = {}
    D = {}
    for pre in ("lib", "orb"):
        if (t / (pre + "_definitions.csv.gz")).exists():
            D[pre], foots[pre] = rd(t / (pre + "_definitions.csv.gz"))
    fill, foots["fill"] = (rd(t / "fill_by_cell.csv") if (t / "fill_by_cell.csv").exists() else (None, "not run"))
    for k, v in foots.items():
        L.append("- %s: `%s`" % ({"lib": "Part 1 (library, counted)", "orb": "Part 2 (opening range, counted)", "fill": "Part 3 (fill-bar check, descriptive)"}[k], v))
    L += ["", "Financing is not charged in screening (I-018): any survivor still has to be re-run in the event simulator with financing before "
          "anything else is done with it. Costs: spread by hour (D-035), published commission; \"zero\" columns are a second pass inside the "
          "same run with spread 0 and commission 0 (same signals; zero spread changes which stop and limit orders fill and which stops are "
          "hit, so its trade counts differ; not counted).", ""]
    # ------------------------------------------------------------------ universe
    for pre, tit in (("lib", "Part 1"), ("orb", "Part 2")):
        if pre not in D:
            continue
        cells, _ = rd(t / (pre + "_cells.csv"))
        ins, _ = rd(t / (pre + "_instruments.csv"))
        if pre == "lib":
            L += ["## Universe and cells", "", "Instruments within the 15% M15 cost rule with M15 history in discovery; cells with at least 5 of them. "
                  "A / B boundary by the rule of s3a on the cell's M15 bars.", ""]
            cc = cells[["cell", "n_instruments", "instruments", "boundary_date", "boundary_rule", "n_definitions"]]
            L += [md(cc), ""]
            ii = ins[["group", "symbol", "first_year", "n_bars", "t_first"]].copy()
            ii["t_first"] = [str(pd.Timestamp(int(x), unit="s").date()) for x in ii["t_first"]]
            ii = ii.rename(columns={"first_year": "first M15 year", "n_bars": "M15 bars", "t_first": "first bar"})
            L += [md(ii), ""]
            sk, _ = rd(t / (pre + "_skipped_units.csv"))
            lo = sk[sk["error"].str.startswith("left out")]
            within = lo[~lo["error"].str.contains("cost rule")]
            L += ["Instruments left out because they are outside the 15%% M15 cost rule: %d (listed in `tables/lib_skipped_units.csv`; reasons: %s)." % (
                  int(lo["error"].str.contains("cost rule").sum()), ", ".join("%s %d" % (k, v) for k, v in
                                                                              lo[lo["error"].str.contains("cost rule")]["error"].str.extract(r"\((\w+)\)")[0].value_counts().items()))]
            L += ["Within the cost rule but not run:", ""]
            L += ["- %s (%s): %s" % (r.symbol, r.group, r.error[len("left out: "):]) for r in within.itertuples()]
            sk_other = sk[~sk["error"].str.startswith("left out")]
            if len(sk_other):
                L += ["", "Other skipped items (%d): see `tables/lib_skipped_units.csv`." % len(sk_other)]
            L.append("")
    # ------------------------------------------------------------------ part 1
    if "lib" in D:
        w = D["lib"]
        c, _ = rd(t / "lib_counts.csv")
        L += ["## Part 1: the library on M15 (counted)", ""]
        L += counts_block(c, "All %d definitions x cells" % len(w)) + [""]
        for flt in ("none", "trend", "trend_session"):
            r = c[c["scope"] == "all"]
        # per filter counts
        rows = []
        for flt, g in w.groupby("filter"):
            rows.append({"filter": flt, "tested": len(g), "passed A": int(g["pass_A"].sum()), "passed B": int(g["pass_B"].sum()), "survivors": int(g["survivor"].sum())})
        L += [md(pd.DataFrame(rows)), ""]
        surv = w[w["survivor"]]
        L += ["Survivors: %d." % len(surv), ""]
        pa = w[w["pass_A"]]
        if len(pa):
            bench, _ = rd(t / "lib_partA_passers_benchmark.csv")
            cols = ["variant_id", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "mean_r_B", "t_weekly_B", "pass_B", "survivor", "pct_mean_A", "pct_t_A", "mean_r_A_zero"]
            cols = [x for x in cols if x in bench.columns]
            L += ["Part-A passers with the random benchmark (500 sets; percentile of the observed value among the random sets):", "",
                  md(bench[cols], {k: f3 for k in ("mean_r_A", "t_weekly_A", "share_inst_pos_A", "mean_r_B", "t_weekly_B", "pct_mean_A", "pct_t_A", "mean_r_A_zero")}), ""]
        near = w.sort_values("t_weekly_A", ascending=False).head(10)[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "mean_r_B", "mean_r_A_zero"]]
        L += ["The ten definitions with the highest part-A t (closest to passing):", "", md(near, {k: f3 for k in ("mean_r_A", "t_weekly_A", "share_inst_pos_A", "mean_r_B", "mean_r_A_zero")}), ""]
        L += ["Pooled by family, filter none (trade-weighted over exits and cells; win rate and mean R per trade, net and at zero cost):", ""]
        d0 = w[w["filter"] == "none"]
        L += [md(pooled(d0, ["setup"]), FMT), ""]
        L += ["Pooled by filter (all families, exits and cells):", "", md(pooled(w, ["filter"]), FMT), ""]
        L += ["Pooled by cell and filter:", "", md(pooled(w, ["cell", "filter"]), FMT), ""]
    # ------------------------------------------------------------------ part 2
    if "orb" in D:
        w = D["orb"]
        c, _ = rd(t / "orb_counts.csv")
        L += ["## Part 2: opening-range breakout and failed breakout (counted)", ""]
        L += counts_block(c, "All %d definitions x cells" % len(w)) + [""]
        L += ["Index sessions: NAS100, US30 and US2000 at 16:30, FRA40 at 10:00; HK50 left out of part 2 (cash open moves against server time). "
              "In the index cell a session therefore has 3 (16:30) or 1 (10:00) contributing instruments; the survivor rule's instrument share is taken over "
              "the instruments that traded.", ""]
        w = w.copy()
        w["reading"] = w["setup"].str[1].map({"B": "breakout", "F": "failed breakout"})
        w["session"] = w["setup"].str[3:7].str[:2] + ":" + w["setup"].str[5:7]
        w["N"] = w["setup"].str[8:].astype(int)
        for flt in ("none", "trend"):
            d = w[w["filter"] == flt]
            L += ["Filter %s, pooled over the cells (trade-weighted):" % flt, "", md(pooled(d, ["session", "N", "reading", "exit"]), FMT), ""]
        L += ["By cell, filter none:", "", md(pooled(w[w["filter"] == "none"], ["cell", "session", "reading", "exit"]), FMT), ""]
        near = w.sort_values("t_weekly_A", ascending=False).head(10)[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "mean_r_B", "mean_r_A_zero"]]
        L += ["The ten definitions with the highest part-A t:", "", md(near, {k: f3 for k in ("mean_r_A", "t_weekly_A", "share_inst_pos_A", "mean_r_B", "mean_r_A_zero")}), ""]
        L += ["Part-A passers: %d; survivors: %d." % (int(w["pass_A"].sum()), int(w["survivor"].sum())), ""]
    # ------------------------------------------------------------------ part 3
    if fill is not None:
        L += ["## Part 3: fill-bar check (descriptive, not counted)", "",
              "I9, I10, I13 on H1 over the M15 universe, filter none. H1 rule = the stage-3f result on H1 bars; M15-resolved = the same H1 orders run on the "
              "M15 bars, so that the protective stop counts only inside the one M15 bar that fills. Part A / B by the cell's M15 boundary; from each "
              "instrument's first M15 bar.", ""]
        rows = []
        for (cell, st, ex, part), g in fill.groupby(["cell", "setup", "exit", "part"], sort=True):
            def pick(rule, cost, col):
                q = g[(g["rule"] == rule) & (g["cost"] == cost)]
                return float(q[col].iloc[0]) if len(q) else np.nan
            nh, nm = pick("H1", "net", "n"), pick("M15", "net", "n")
            sh, sm = pick("H1", "net", "n_fill_hour_stop"), pick("M15", "net", "n_fill_hour_stop")
            rows.append({"cell": cell, "setup": st, "exit": ex, "part": part, "trades H1": int(nh), "trades M15": int(nm),
                         "fill-hour stop-outs H1": int(sh), "fill-hour stop-outs M15": int(sm), "share remaining": (sm / sh) if sh > 0 else np.nan,
                         "net R H1": pick("H1", "net", "mean_r"), "net R M15": pick("M15", "net", "mean_r"),
                         "zero R H1": pick("H1", "zero", "mean_r"), "zero R M15": pick("M15", "zero", "mean_r")})
        pt = pd.DataFrame(rows)
        L += [md(pt, {"share remaining": pc, "net R H1": f3, "net R M15": f3, "zero R H1": f3, "zero R M15": f3}), ""]
        agg = []
        for (st, ex, part), g in fill.groupby(["setup", "exit", "part"], sort=True):
            def sm_(rule, cost, col):
                return float(g[(g["rule"] == rule) & (g["cost"] == cost)][col].sum())
            def mr(rule, cost):
                n = sm_(rule, cost, "n")
                return sm_(rule, cost, "sum_r") / n if n > 0 else np.nan
            sh, sm = sm_("H1", "net", "n_fill_hour_stop"), sm_("M15", "net", "n_fill_hour_stop")
            agg.append({"setup": st, "exit": ex, "part": part, "trades H1": int(sm_("H1", "net", "n")), "trades M15": int(sm_("M15", "net", "n")),
                        "fill-hour stop-outs H1": int(sh), "M15": int(sm), "share remaining": sm / sh if sh > 0 else np.nan,
                        "net R H1": mr("H1", "net"), "net R M15": mr("M15", "net"), "zero R H1": mr("H1", "zero"), "zero R M15": mr("M15", "zero")})
        L += ["Pooled over the three cells:", "", md(pd.DataFrame(agg), {"share remaining": pc, "net R H1": f3, "net R M15": f3, "zero R H1": f3, "zero R M15": f3}), ""]
        pos = pt[(pt["net R M15"] > 0)]
        L += ["Cells x exits x parts with a positive net M15-resolved mean R: %d of %d." % (len(pos), len(pt)), ""]
    L += ["## Decisions", ""] + ["%d. %s" % (k + 1, x) for k, x in enumerate(DECISIONS)] + [""]
    return "\n".join(L) + "\n"


def write(out: Path, extra: str = "") -> Path:
    p = out / "findings.md"
    p.write_text(build(out) + extra, encoding="utf-8")
    return p


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE))
    print(write(Path(ap.parse_args().out)))
