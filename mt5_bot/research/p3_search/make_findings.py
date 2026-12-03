# -*- coding: utf-8 -*-
"""Builds findings.md from tables/*.csv (numbers are read, not typed) around the hand-written text in
findings_text.md placeholders {{table:name}}."""
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
T = HERE / "tables"


def rd(name):
    return pd.read_csv(T / name, comment="#")


def md(df, floatfmt="%.3f"):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join((floatfmt % v) if isinstance(v, float) and v == v else
                                     ("" if v != v else str(v)) for v in r) + " |")
    return "\n".join(out)


def table(name):
    cnt = rd("s1a_counts.csv")
    cells = rd("s1_cells.csv")
    if name == "counts":
        d = cnt.copy()
        d["expected_pass_A_by_chance"] = d["expected_pass_A_by_chance"].round(2)
        d["expected_survivors_by_chance"] = d["expected_survivors_by_chance"].round(3)
        return md(d, "%.3f")
    if name == "cells":
        d = cells.copy()
        d["h1_skipped_share"] = d["n_entry_fail_bars"] / d["n_bars"]
        d = d[["tf", "track", "group", "n_instruments", "n_bars", "boundary_date", "boundary_rule",
               "share_bars_before_fixed_date", "share_bars_before_boundary", "events_A_T32_long", "events_B_T32_long",
               "h1_skipped_share", "n_passA", "n_1b", "ml_note"]]
        d["h1_skipped_share"] = d["h1_skipped_share"].where(d["tf"] == "H1")
        return md(d.sort_values(["tf", "track", "group"]), "%.3f")
    if name == "survivors":
        s = rd("s1a_survivors.csv")
        b = rd("s1b_partA_passers_trades.csv")
        b = b[b["survivor"]][["tf", "track", "group", "feature", "bin_label", "direction", "exit", "trades_A",
                              "trade_mean_r_A", "bench_pctile_A", "trades_B", "trade_mean_r_B", "trade_t_B",
                              "bench_mean_B", "bench_p95_B", "bench_pctile_B"]]
        d = s[["tf", "track", "group", "feature", "bin_label", "direction", "exit", "n_A", "mean_r_A", "t_A",
               "share_pos_A", "n_B", "mean_r_B", "t_B", "share_pos_B", "base_mean_r_A", "base_mean_r_B",
               "excess_r_A", "excess_r_B"]].merge(b, on=["tf", "track", "group", "feature", "bin_label", "direction", "exit"])
        return md(d.sort_values(["group", "exit", "t_B"], ascending=[True, True, False]), "%.3g")
    if name == "baseline":
        b = rd("s1a_baseline_unconditional.csv")
        return md(b[["tf", "track", "group", "direction", "exit", "n_A", "mean_r_A", "t_A", "n_B", "mean_r_B", "t_B"]]
                  .query("t_A >= 3 or t_B >= 2 or t_A <= -3 or t_B <= -2"), "%.3g")
    if name == "ml":
        m = rd("s1c_results.csv")
        return md(m[["tf", "track", "group", "side", "selection", "events_A_train", "events_B", "n_B_selected",
                     "share_B_selected", "mean_r_B", "t_B", "share_pos_B", "base_mean_r_B_all_events", "excess_r_B",
                     "mean_r_A_insample"]], "%.3g")
    if name == "importance":
        i = rd("s1c_importance.csv")
        i = i[i["rank"] <= 3]
        g = i.groupby(["tf", "track", "group", "side"]).apply(
            lambda d: ", ".join("%s (%.4f)" % (f, v) for f, v in zip(d["feature"], d["importance_mean_mse_increase"]))
        ).reset_index(name="top-3 by permutation importance on part B (MSE increase)")
        return md(g)
    if name == "excluded":
        e = rd("s1_excluded_instruments_and_cells.csv")
        e = e[~e["error"].str.startswith("excluded")]
        return md(e[["tf", "track", "group", "symbol", "error"]])
    if name == "dash24":
        e = rd("s1_excluded_instruments_and_cells.csv")
        e = e[e["error"].str.startswith("excluded")]
        return md(e[["tf", "track", "group", "symbol"]])
    if name == "binning":
        return md(rd("s1a_binning.csv")[["feature", "kind", "n_bins", "bins", "rule"]])
    raise KeyError(name)


def main():
    src = (HERE / "findings_text.md").read_text(encoding="utf-8")
    out = re.sub(r"\{\{table:(\w+)\}\}", lambda m: table(m.group(1)), src)
    (HERE / "findings.md").write_text(out, encoding="utf-8")
    print("findings.md written, %d chars" % len(out))


if __name__ == "__main__":
    main()
