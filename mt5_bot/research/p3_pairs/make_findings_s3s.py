# -*- coding: utf-8 -*-
"""Writes findings_s3s.md (s3r energy and shares, s3s part 1 and 2) from the tables of the logged runs and appends it to findings.md (after regenerating the s3r part)."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
T = HERE / "tables"
A1, A2, B, C1, C2, C3 = "P3-0101", "P3-0102", "P3-0103", "P3-0104", "P3-0105", "P3-0106"


def rd(f):
    return pd.read_csv(T / f, comment="#")


def md(df, fmt="%.3f"):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(("n/a" if not np.isfinite(v) else fmt % v) if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |")
    return "\n".join(out)


def main():
    sys.path.insert(0, str(HERE.parents[1]))
    from research.p3_pairs import stretch as S
    dh = json.load(open(HERE.parents[1] / "runs" / C1 / "run.json"))["data_hash"]
    L = ["\n\n# s3r energy and shares, s3s extreme stretch (programme v1.27) - findings\n",
         "Footer: runs %s (s3r part 1), %s (s3r part 2, counted), %s (s3s part 1, not counted), %s (s3s part 2 metals / indices / all, counted), %s (s3s part 2 energy, counted), %s (s3s part 2 shares, counted) | "
         "data hash %s | loader %s | cost model cm-mt5-0.1 | D1 discovery bars of the tracks | programme SHA-256 3cbdec38c997c33c836bd076fec95194a223433eb8398e4f0999405f163000f3\n" % (A1, A2, B, C1, C2, C3, dh, S.REQUIRED_LOADER)]
    L.append("## Numbered decisions (s1-s8; s3r decisions 1-8 as in the first part of this file, except that D-051 is no longer applied by this module)\n")
    doc = S.__doc__.split("(written before any s3s run; also in findings.md; the s3r decisions 1, 2, 7, 8 of pairs_def.py stay):")[1]
    L.append(doc.strip() + "\n")
    L.append(" s8. Instruments of the fixed pair list that are on the discovery list but outside the stage-1 active D1 cells (GOOGL.US, JPM.US, MA.US, V.US, long track) are loaded directly from the instrument table with their own track; the loader rules apply the same way.")
    L.append(" s9. A definition's boundary is the s3a boundary of its track from the bar times of ALL instruments of the definition (decision 7 of s3r, unchanged). Where a pair trades only in a short window that lies after that boundary, all its weeks are part B (energy: no part-A weeks at all). A boundary from the common days of the pairs would be a different rule; it was not applied (new variants if wanted).")
    L.append(" s10. Commission: metals have no established commission (specification 'not set'), the engine charges 0. Indices and SpotBrent / SpotCrude are 'spread-only market' (0). Shares: the cost model's published share commission, 0.02 USD per share per side (engine: per-share-side kind, established; part 1: the cost-table round trip). Dividends on short share CFDs and changes of financing rates over time are not modelled (today's specification rates for all history).")
    L.append(" s11. s3s 'all' = metals + indices pairs (9 pairs), as in s3r. Groups energy and shares are run as separate logged runs; their definitions count.\n")
    L.append("## Pairs: histories, run and left out (loader v5)\n")
    L.append(md(rd("a1_%s_pair_histories.csv" % A1).drop(columns=["track_1"]), "%.0f") + "\n")
    L.append("Left out:\n\n" + md(rd("a1_%s_pairs_left_out.csv" % A1)) + "\n")
    L.append("Energy: SpotBrent-SpotCrude now has a common discovery history (259 days, 2018-01-02 .. 2018-12-31): D-057 no longer cuts SpotBrent's start; only the 2018 overlap exists because SpotCrude's discovery data end 2018-12-31 and SpotBrent starts 2018-01-02. n = 120 leaves about 139 usable days.\n")
    L.append("Share pairs: KO.US-PEP.US, XOM.US-CVX.US (recent track, 2020-01-02 .. 2021-12-31), HD.US-LOW.US (2021 only), V.US-MA.US (long track 2008 .. 2018). JPM.US-BAC.US (JPM long, BAC recent) and GOOG.US-GOOGL.US (GOOG recent, GOOGL long) have no common day: left out. Boundaries of the share definitions: see the `boundary_rule` column of the part-2 tables; the shares group uses the recent-track boundary (fixed 2020-01-01 on the pooled times of the definition), so V.US-MA.US (long) falls in part A and the three recent pairs in part B.\n")
    L.append("## s3r part 1, energy and shares (run %s, part A only, not counted)\n" % A1)
    L.append(md(rd("a1_%s_per_group.csv" % A1).drop(columns=["rule", "k", "X", "T"])) + "\n")
    L.append(md(rd("a1_%s_per_pair.csv" % A1).drop(columns=["rule", "k", "X", "T"])) + "\n")
    d2 = rd("a2_%s_definitions.csv" % A2)
    cols = ["id", "A_mean", "A_t", "A_weeks", "A_pos", "B_mean", "B_t", "B_weeks", "B_pos", "zero_A_mean", "zero_A_t", "zero_B_mean", "zero_B_t", "ret_per_year", "max_dd", "tickets", "declined_share", "boundary_rule", "passed_A", "survivor"]
    L.append("## s3r part 2, energy and shares (run %s, counted)\n" % A2)
    L.append(md(d2[cols]) + "\n")
    L.append(md(d2[["id", "gross_usd", "spread_usd", "commission_usd", "financing_usd", "net_usd", "zero_net_usd", "rejected_margin", "stop_outs"]], "%.1f") + "\n")
    L.append("Per pair and part (USD):\n\n" + md(rd("a2_%s_per_pair.csv" % A2), "%.1f") + "\n")
    L.append("## s3s part 1 (run %s, descriptive, part A only, not counted)\n" % B)
    L.append("Rows 'rule s3r' are the §3r every-crossing events on the same loader-v5 data (metals + indices, k 2.0): they equal P3-0094 to the last digit (347 and 213 events, same means), so the loader change moved nothing for metals and indices. "
             "The row k 2.0 / X0 / T0 under the s3s rules uses the armed rule (one event per excursion until |z| has been inside 1), which gives fewer events than P3-0094.\n")
    L.append("Metals + indices (the §3r groups):\n\n" + md(rd("b_%s_metals_indices.csv" % B)) + "\n")
    pg = rd("b_%s_per_group.csv" % B)
    for g in ("metals", "indices", "energy", "shares"):
        L.append("Group %s:\n\n" % g + md(pg[pg["group"] == g]) + "\n")
    L.append("Pooled over all groups (s3s rules):\n\n" + md(rd("b_%s_pooled.csv" % B).query("rule == 's3s'")) + "\n")
    L.append("Per pair: `tables/b_%s_per_pair.csv`.\n" % B)
    for run, nm, f in ((C1, "metals / indices / all (72 definitions)", "c_%s" % C1), (C2, "energy (24 definitions)", "c_%s" % C2), (C3, "shares (24 definitions)", "c_%s" % C3)):
        d = rd("%s_definitions.csv" % f)
        L.append("## s3s part 2, %s (run %s, counted)\n" % (nm, run))
        L.append("Definitions %d; part-A passers %d; survivors %d; definitions without a trade %d; with at least 100 part-A weeks %d.\n" % (len(d), int(d["passed_A"].sum()), int(d["survivor"].sum()), int((d["tickets"] == 0).sum()), int((d["A_weeks"] >= 100).sum())))
        L.append(md(d[["id", "A_mean", "A_t", "A_weeks", "A_pos", "B_mean", "B_t", "B_weeks", "B_pos", "zero_A_mean", "zero_A_t", "zero_B_mean", "zero_B_t", "tickets", "declined_share", "max_dd"]]) + "\n")
        L.append(md(d[["id", "gross_usd", "spread_usd", "commission_usd", "financing_usd", "net_usd", "zero_net_usd"]], "%.1f") + "\n")
        L.append("Per pair and part (USD): `tables/%s_per_pair.csv`; per year `tables/%s_per_year.csv.gz`; per instrument `tables/%s_per_instrument.csv.gz`.\n" % (f, f, f))
    (HERE / "findings_s3s.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, str(HERE / "make_findings.py")], check=True)
    (HERE / "findings.md").write_text((HERE / "findings.md").read_text(encoding="utf-8") + "\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
