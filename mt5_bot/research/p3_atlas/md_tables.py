# -*- coding: utf-8 -*-
"""Print compact markdown digests of the batch-1 tables (used to compose findings.md; numbers are read
from tables/*.csv, never typed)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402


def md(df, floatfmt="%.3g"):
    cols = [str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join((floatfmt % v if isinstance(v, (float, np.floating)) and np.isfinite(v)
                                      else ("" if isinstance(v, float) and not np.isfinite(v) else str(v)))
                                     for v in r) + " |")
    return "\n".join(out)


def T(n):
    return C.read_table(C.TABLES / n)


def main(which):
    if which == "y":
        y = T("y_yardsticks.csv")
        b = y[y.leg == "both"].copy()
        b["cell"] = b.apply(lambda r: "%+.3f (%d%%) n=%d" % (r.mean_r, round(r.percentile_vs_y0), r.n_trades), axis=1)
        p = b.pivot_table(index=["tf", "track", "group"], columns="yardstick", values="cell", aggfunc="first").reset_index()
        y0 = b.groupby(["tf", "track", "group"])["y0_mean_r"].mean().reset_index()
        print(md(p.merge(y0, on=["tf", "track", "group"])))
    elif which == "y_detail":
        y = T("y_yardsticks.csv")
        print(md(y[y.leg == "both"][["tf", "track", "group", "yardstick", "n_trades", "win_rate", "profit_factor",
                                     "reward_risk", "mean_r", "t_stat", "mean_r_first_half", "mean_r_second_half",
                                     "share_instr_positive", "y0_mean_r", "y0_p05", "y0_p95", "percentile_vs_y0"]]))
    elif which == "y_legs":
        y = T("y_yardsticks.csv")
        print(md(y[y.leg != "both"][["tf", "track", "group", "yardstick", "leg", "n_trades", "mean_r", "y0_mean_r",
                                     "percentile_vs_y0"]]))
    else:
        t = T(which)
        print(md(t))


if __name__ == "__main__":
    main(sys.argv[1])
