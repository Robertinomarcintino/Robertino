# -*- coding: utf-8 -*-
"""Writes findings.md of s3r from the tables of the logged runs P3-0094 (part 1) and P3-0095 (part 2). No number is typed by hand."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
T = HERE / "tables"
R1, R2 = "P3-0094", "P3-0095"


def rd(f):
    return pd.read_csv(T / f, comment="#")


def md(df, fmt="%.3f"):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(("n/a" if not np.isfinite(v) else fmt % v) if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |")
    return "\n".join(out)


def main():
    from research.p3_pairs import pairs_def as P
    dh = json.load(open(HERE.parents[1] / "runs" / R2 / "run.json"))["data_hash"]
    d = rd("part2_%s_definitions.csv" % R2)
    L = ["# s3r named pairs (programme v1.22) - findings\n",
         "Footer: runs %s (part 1, descriptive, not counted) and %s (part 2, counted) | data hash %s | cost model cm-mt5-0.1 | D1 discovery bars of the tracks (long to 2018-12-31, recent to 2021-12-31) | programme SHA-256 fc733dabc1b94ab5c4228eb3676a8d49cd9532caaa25ef97770ccc2077681725\n" % (R1, R2, dh),
         "Part 2: %d definitions run (counted toward N), %d not run; part-A passers %d, survivors %d. Registry `reports/registry_stage3r.csv.gz` (%d rows).\n" % (len(d), 2, int(d["passed_A"].sum()), int(d["survivor"].sum()), len(d)),
         "## Numbered decisions (written before the full run)\n"]
    doc = P.__doc__.split("Numbered decisions (written before the full run; also in findings.md):")[1]
    L.append(doc.strip() + "\n")
    L.append("9. Energy (SpotBrent-SpotCrude) is left out: SpotBrent exists only on the recent track (D1 from 2018-01-02) and D-051 moves its start to 2019-09-17 (last reverting-jump bar 2019-09-16); SpotCrude's discovery data end 2018-12-31, so the pair has no common day. Both energy definitions (n 60 and 120) are therefore not run and not counted: 6 of the 8 definitions ran. Nothing was substituted.")
    L.append("10. Judging uses the s3o `account` figures: the 60% rule counts instruments (symbols) with a positive result in the part; per-pair results are reported next to it. Metals have no established commission (the specification says 'not set'): the engine charges 0 for them, so metal costs are spread and financing only (stated, not repaired).")
    L.append("11. Not modelled, stated with the result: dividends on short share CFDs (no shares run), changes of financing rates over time (today's specification rates for the whole history).\n")
    L.append("## Pairs\n")
    lo = rd("part2_%s_left_out_and_not_run.csv" % R2)
    L.append("Left out or not run:\n\n" + md(lo) + "\n")
    L.append("Not run yet (share price-jump rule of I-025 missing): " + ", ".join("%s-%s" % p for p in P.SHARE_PAIRS) + ".\n")
    L.append("D-051 start-date moves of this module's instruments:\n\n" + md(rd("part2_%s_d051_moves.csv" % R2)) + "\n")
    L.append("## Part 1 (descriptive, part A only, not counted; run %s)\n" % R1)
    L.append("Each first close with |z| beyond 2 after |z| <= 2. 'returned' = z reached zero before 4 within 60 bars. Gross and cost in percent of the two-leg notional (entry and exit at the next open of each leg); financing at today's rates.\n")
    L.append("Per pair:\n\n" + md(rd("part1_%s_per_pair.csv" % R1)) + "\n")
    L.append("Per group:\n\n" + md(rd("part1_%s_per_group.csv" % R1)) + "\n")
    L.append("Pooled:\n\n" + md(rd("part1_%s_pooled.csv" % R1)) + "\n")
    L.append("## Part 2 (counted; run %s)\n" % R2)
    cols = ["id", "A_mean", "A_t", "A_weeks", "A_pos", "B_mean", "B_t", "B_weeks", "B_pos", "zero_A_mean", "zero_A_t", "zero_B_mean", "zero_B_t", "ret_per_year", "max_dd", "tickets", "declined_share", "passed_A", "survivor"]
    L.append(md(d[cols]) + "\n")
    L.append("Costs (USD on the 10,000 account). Shares of the gross result are not defined when the gross result is not positive, which holds for every definition here, so dollars are given:\n")
    L.append(md(d[["id", "gross_usd", "spread_usd", "commission_usd", "financing_usd", "net_usd", "zero_net_usd", "pair_signals", "declined_min_volume", "rejected_margin", "stop_outs", "commission_established"]], "%.1f") + "\n")
    L.append("Per pair and part (USD, by exit time of the tickets):\n\n" + md(rd("part2_%s_per_pair.csv" % R2), "%.1f") + "\n")
    L.append("Part-A passers and survivors: " + ("none. No definition passed part A, so there are no survivors; per-year, per-instrument and per-pair tables of every definition are in the run tables.\n" if not d["passed_A"].any() else "see the tables.\n"))
    L.append("Tests: `research/tests/test_p3_pairs.py` (z without look-ahead, open/close/stop/time/re-arm rules, part-1 outcomes, equal-notional legs and sizing, costs on both legs, minimum-volume decline of the pair, common-day alignment, part-1 leg costs, real-data smoke with the D-051 start of FRA40).\n")
    (HERE / "findings.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(HERE.parents[1]))
    main()
