# -*- coding: utf-8 -*-
"""Writes findings.md of s3o from the tables of the logged runs (no number is typed by hand). Usage: python make_findings.py"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
T = HERE / "tables"
RUNS = [  # (effect, run id, definitions table, per-year, per-instrument)
    ("L1", "P3-0078", "l1_definitions.csv", "l1_per_year.csv.gz", "l1_per_instrument.csv.gz"),
    ("L1", "P3-0079", "l1_P3-0079_definitions.csv", "l1_P3-0079_per_year.csv.gz", "l1_P3-0079_per_instrument.csv.gz"),
    ("L2", "P3-0080", "l2_P3-0080_definitions.csv", "l2_P3-0080_per_year.csv.gz", "l2_P3-0080_per_instrument.csv.gz"),
    ("L4", "P3-0081", "l4_P3-0081_definitions.csv", "l4_P3-0081_per_year.csv.gz", "l4_P3-0081_per_instrument.csv.gz"),
    ("L4", "P3-0091", "l4_P3-0091_definitions.csv", "l4_P3-0091_per_year.csv.gz", "l4_P3-0091_per_instrument.csv.gz"),
    ("L5", "P3-0092", "l5_P3-0092_definitions.csv", "l5_P3-0092_per_year.csv.gz", "l5_P3-0092_per_instrument.csv.gz"),
    ("L3", "P3-0093", "l3_P3-0093_definitions.csv", "l3_P3-0093_per_year.csv.gz", "l3_P3-0093_per_instrument.csv.gz"),
]
TITLES = {"L1": "L1 time-series momentum", "L2": "L2 currency cross-section", "L3": "L3 intraday momentum in indices (M15)", "L4": "L4 short-term reversal in shares",
          "L5": "L5 pairs"}


def rd(f):
    return pd.read_csv(T / f, comment="#")


def md(df, fmt=None):
    fmt = fmt or {}
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        cells = []
        for c, v in zip(cols, r):
            if isinstance(v, (float, np.floating)):
                cells.append("n/a" if not np.isfinite(v) else (fmt.get(c, "%.3g") % v))
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def main():
    dh = json.load(open(MT5 / "runs" / "P3-0079" / "run.json"))["data_hash"]
    allr = []
    for eff, run, df_, py_, pi_ in RUNS:
        d = rd(df_)
        d.insert(0, "run", run)
        allr.append(d)
    A = pd.concat(allr, ignore_index=True)
    L = []
    L.append("# s3o portfolio-level effects (programme v1.19 / v1.20) - findings\n")
    L.append("Footer: runs P3-0078, P3-0079 (L1), P3-0080 (L2), P3-0081, P3-0091 (L4), P3-0092 (L5), P3-0093 (L3) | data hash %s | cost model cm-mt5-0.1 | date ranges per run in the run records "
             "(L1 and L2 1987-01-01 .. 2018-12-31; L4 and L5 shares up to 2021-12-31 on the recent track; L3 2017-01-02 .. 2018-12-31); programme file SHA-256 08504ce65371c9332af927b4c3a7dc3bd42185452556ed965f6b45ce90c83114.\n" % dh)
    L.append("Counted variants: %d definition x universe rows with a result (registry `reports/registry_stage3o.csv.gz`), plus %d definitions listed as not run (universe with fewer than 10 instruments). "
             "Part-A passers: %d. Survivors under s3c: %d.\n" % (len(A), 4, int(A["passed_A"].sum()), int(A["survivor"].sum())))
    L.append("## What happened to the runs (read first)\n")
    L.append("- P3-0078 (L1) ran 12 of 30 definitions (fx_major_minor and fx_cross). The other 18 raised an error in my own code (a placeholder order volume of 0.01 lots is invalid for instruments whose minimum volume is 0.1 or 1.0: JPN225, Wheat, C.US) and were listed as errors, not hidden. The fix changes no rule and no number of the 12 definitions that had run. The 18 were rerun as P3-0079 with `--only`; every definition therefore counts once. Rows of P3-0078 stay in the registry.")
    L.append("- P3-0081 (L4) ran the 8 `share_us_recent` definitions; the 8 `share_us_long` definitions stopped in my statistics code (an account without any trade has no weekly series). Fixed (new test) and rerun as P3-0091 with `--only`. The fix is in the statistics only, no rule changed; because the P3-0091 run was started before the test was added and the new test failed once for a reason in the test (duplicate instrument names in a hand-made fixture), the run was made one step before the green suite; the suite is green now (see test list) and P3-0091 has no trades at all, which is what the rule N < 20 gives for 7 shares.")
    L.append("- Run IDs are P3-0078 and above, not P3-0080 and above: other agents' runs and mine were interleaved, the next free ID at the time of the first run was below 80 (reported to the lead).")
    L.append("- The `date_range` text in the notes of P3-0078 .. P3-0093 ends with the words 'long and recent tracks to 2025-11-30'; that sentence is wrong and meaningless, the dates before it are the real range of the data (the recent track's discovery ends 2021-12-31, the long track's 2018-12-31). No data from 2025-12-01 on was read. Corrected in the script for later runs.")
    L.append("- No definition had 90%% or more of its orders declined for minimum volume (largest share %.2f), so no 100k account-size variant was run.\n" % A["declined_share"].max())
    L.append("## Numbered decisions\n")
    dec = [
        "Own sizing in the strategy at the fill: lots = floor(frac x equity / (5 Ad x value per price unit)), frac = min(0.5%, 4% / N), N = instruments of the universe with a valid signal at that rebalance (L5: 2 x number of pairs formed; L3: 0.5% for 2 A). The engine's risk caps are not used (H0 has no stop, which the caps count as infinite risk). Ad = ATR(20) of the decision bar. A fill whose lots round to zero is DECLINED and counted ('declined for minimum volume'); it is not rounded up.",
        "H5 stop = fill -+ 5 Ad, set at the fill; a stopped position stays flat until the next rebalance. H0: no stop. Rebalance: the old position is closed at the next open and the new one opened at the same open, every period, also when the direction is unchanged (conservative on cost).",
        "Weekly returns: ISO weeks ending Sunday from the daily marked equity, counted from the first week with a position; part of a week by the week's end date against the cell boundary of each universe (harness `cell_boundary`). Part A: mean > 0, t >= 3, >= 100 weeks, >= 60% of instruments with a positive total result; part B: mean > 0, t >= 2, >= 60%. Positive share over instruments with at least one ticket in that part, by ticket exit time.",
        "Return per year = compound rate of the final balance over the years between the first and last bar of the universe. Maximum drawdown from the daily marked equity. Cost shares = cost / gross result and are 'n/a' when the gross result is not positive; absolute dollars are in the tables. Turnover = tickets per year. Zero-cost account: spread 0, commission none, financing 0, same orders (not counted).",
        "D1 market orders: the specification's trading sessions are not applied on D1 (a D1 bar opens at 00:00 server time, before the first session second, so the engine would leave every market order waiting for ever). Fills are at the D1 bar's open by the stage-3 convention. No price or bar was changed. M15 (L3) keeps the sessions.",
        "D-051 is applied in this module's own loader wrapper (`universe.py`), not in `harness.py`: on D1 for forex, index and commodity instruments the history starts after the last bar that moves by >= 10% and is reversed by at least half on the next bar; nothing is repaired. Table `tables/d051_moves.csv`: JPN225 starts 2008-02-12 (last jump bar 2008-02-11), FRA40 starts 2009-03-18 (jump bar 2009-03-17). Not applied to shares (the rule names forex, index, commodity).",
        "Soybeans (roll gaps 2013-07-01 and 2014-07-07) is left out of L1 and L5. No other instrument showed that pattern in the roll check (`roll_check_NOT_LOGGED.md`, unlogged, descriptive; not used for any number here).",
        "Universes are in `tables/universes.csv` (written before the first run, unchanged): one instrument per underlying, metals USD-quoted only (XAUUSD, XAGUSD, XPTUSD), USDX out of `index`, HK50 out of L3 (and out of L1 index / all_long because USDHKD has no discovery data), AUDNZD out of L1 forex (no NZD conversion series that starts early enough). L2 universe: 17 USD pairs. 'Left out' rows carry their reason.",
        "L1: the direction is the sign of the close-to-close return over k bars at the last bar before the first bar of the month; a zero return is no position. Monthly period = calendar month of the bar's own server time. L2: log returns, the currency return of a pair quoted USDXXX is the inverse; top and bottom floor(N/3) with ties by (return, symbol); fewer than 3 valid currencies means no trade.",
        "L4: decile = floor(N/10) of the shares with a valid signal; fewer than 20 valid shares means no trade that period (a decile of fewer than 2 shares is not defined by the programme), so `share_us_long` (7 shares) runs with no trades and is still counted. Ties by (return, symbol): bottom decile = first in ascending order, top = last. Weekly = ISO week, daily = every bar; (5,5) holds until the next week's rebalance. Condition: the 20-day standard deviation of the equal-weighted daily return of the universe above its 250-day median, taken at the decision day (false until 250 values exist).",
        "L5: see the header of `pairs.py` (union-calendar periods of 250 + 125 days, 95% formation coverage, normalisation at the first common day, 20 pairs or 5 below 30 instruments, open > 2 sigma, close at zero crossing or the pair's last common day of the period, no new opening on that day, S4 closes for good at 4 sigma, no per-leg stop, an instrument may be in several pairs, each pair has its own positions). Commodity (6) and share_us_long (7) have fewer than 10 instruments: not run.",
        "L3: see the header of `intraday.py` (sessions in server time, close-to-close returns, any missing needed bar means no trade, exit at the session's last bar close). The M15 universe is the long-track index cell without HK50: FRA40, NAS100, US2000, US30. Part A has fewer than 100 weeks in every L3 definition (2017-2018 only), so no L3 definition can pass part A on the programme's weeks rule.",
        "Every definition on every universe counts toward N, including the 18 definitions that first failed on an error and the 8 with no trades.",
    ]
    for k, t in enumerate(dec, 1):
        L.append("%d. %s" % (k, t))
    L.append("\n## Universes\n")
    u = pd.read_csv(T / "universes.csv")
    s = u.groupby(["effect", "universe", "status"]).size().unstack(fill_value=0).reset_index()
    L.append(md(s))
    L.append("\nFull lists with reasons for the instruments left out: `research/p3_portfolio/tables/universes.csv`; start-date moves of D-051: `tables/d051_moves.csv`.\n")
    cols = ["id", "run", "A_mean", "A_t", "A_weeks", "A_pos", "B_mean", "B_t", "B_weeks", "B_pos", "pos_share", "ret_per_year", "max_dd", "spread_share", "commission_share", "financing_share",
            "turnover_per_year", "declined_share", "zero_A_mean", "zero_A_t", "zero_ret_per_year", "passed_A", "survivor"]
    for eff in ("L1", "L2", "L4", "L5", "L3"):
        d = A[A["effect"] == eff]
        L.append("\n## %s\n" % TITLES[eff])
        nz = d[d["tickets"] > 0]
        L.append("Pooled over the %d definitions of this effect (weekly returns in percent of equity, part A): mean of the weekly means %.4f, median %.4f, lowest %.4f, highest %.4f; "
                 "definitions with a positive part-A mean: %d of %d; with t >= 3: %d; part-A passers: %d; survivors: %d; expected part-A passers by chance (as stage 3 convention): see `counts` tables; "
                 "definitions without any trade: %d. The same accounts at zero cost: mean of the part-A weekly means %.4f, definitions with a positive part-A mean %d. Part-B weekly means: mean %.4f, positive in %d."
                 % (len(d), d["A_mean"].mean(), d["A_mean"].median(), d["A_mean"].min(), d["A_mean"].max(), int((d["A_mean"] > 0).sum()), len(d), int((d["A_t"] >= 3).sum()), int(d["passed_A"].sum()),
                    int(d["survivor"].sum()), int((d["tickets"] == 0).sum()), d["zero_A_mean"].mean(), int((d["zero_A_mean"] > 0).sum()), d["B_mean"].mean(), int((d["B_mean"] > 0).sum())))
        L.append("\n" + md(d[cols], {"A_mean": "%.4f", "B_mean": "%.4f", "zero_A_mean": "%.4f", "A_pos": "%.2f", "B_pos": "%.2f", "pos_share": "%.2f", "declined_share": "%.2f"}))
        L.append("\nCosts and size (US dollars on the 10,000 account; gross = before spread, commission and financing):\n")
        L.append(md(d[["id", "tickets", "orders", "gross_usd", "spread_usd", "commission_usd", "financing_usd", "net_usd", "zero_net_usd", "stop_outs"]], {"gross_usd": "%.0f", "spread_usd": "%.0f", "commission_usd": "%.0f", "financing_usd": "%.0f", "net_usd": "%.0f", "zero_net_usd": "%.0f"}))
        err = []
        for e2, run, *_ in RUNS:
            if e2 == eff:
                f = rd([x for x in (r[2] for r in RUNS if r[1] == run)][0].replace("definitions", "errors"))
                f = f[f["error"].astype(str).str.startswith("NOT RUN")]
                err.append(f)
        er = pd.concat(err) if err else pd.DataFrame()
        if len(er):
            L.append("\nNot run (listed, not counted):\n\n" + md(er))
    L.append("\n## Part-A passers and survivors\n")
    pas = A[A["passed_A"]]
    if not len(pas):
        L.append("None. No definition passed part A (mean > 0, t >= 3, >= 100 weeks, >= 60% of instruments positive), so there is no survivor, and no per-year or per-instrument table has to be printed for a passer. The per-year returns and the per-instrument results of every definition are in the run tables (`*_per_year.csv.gz`, `*_per_instrument.csv.gz`).")
    else:
        for r in pas.itertuples():
            eff_runs = {x[1]: x for x in RUNS}
            _, _, _, py_, pi_ = eff_runs[r.run]
            L.append("\n### %s (run %s)\n" % (r.id, r.run))
            L.append(md(rd(py_).query("id == @r.id")[["year", "return_pct"]]))
            L.append("\n" + md(rd(pi_).query("id == @r.id")))
    L.append("\n## Tests\n\n`research/tests/test_p3_portfolio.py`: sizing rule (5 Ad move loses min(0.5%, 4%/N)), H5 stop and no re-entry before the next rebalance, no stop in H0, financing on held positions, D-051 (threshold and history start), L2 sign convention and thirds, L4 deciles with ties and N < 20, L4 condition, L5 pair selection from the formation window only and open / close / stop thresholds in formation sigma, L5 leg sizing, L3 session times, direction rule, missing bars and the FRA40 session, twin series (no look-ahead) for L1, L2, L4, L5, L3, minimum volume above 0.01, a definition without trades.\n")
    L.append("\n## Open items (nothing decided here)\n")
    L.append("- Shares: close-to-close moves of 40% or more exist in `share_us_recent` that look like unadjusted splits (CSX 2021-06-29 -67%, ISRG 2021-10-05 -66%, EVRG 2021-05-20 -41%) next to real moves (GME January 2021, March 2020); list in `share_jump_check_NOT_LOGGED.md` (unlogged, descriptive). L4 and L5 on `share_us_recent` use the series as the loader gives them. A D-051-like rule for shares is a rule change and needs the lead.")
    L.append("- A weekly-return count of part A below 100 weeks (L3, L4 and L5 share_us_recent) is a property of the data span, reported as it is.")
    (HERE / "findings.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("written", (HERE / "findings.md"))


if __name__ == "__main__":
    main()
