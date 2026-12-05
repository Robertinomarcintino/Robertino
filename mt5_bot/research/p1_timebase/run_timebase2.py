# -*- coding: utf-8 -*-
"""P1-TB02: classify the weeks of the confirmation period (2019-01-07 .. 2022-11-21 Mondays) by BAR TIMES ONLY (addendum 16).

    python research/p1_timebase/run_timebase2.py

Bars are read only through dl.load_bars(..., period="structure") (time column only); times from 2022-12-01 on are discarded at once and never used.
EURUSD H1. Comparison: the same code on the discovery years 2017-2018. Not counted; measurement only."""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_timebase")

import datetime as dt  # noqa: E402
import hashlib  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p1_timebase import timebase as TB  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402

RUN_ID = "P1-TB02"
SCRIPT = "research/p1_timebase/run_timebase2.py"
ADDENDUM = MT5 / "library" / "00_phase3_programme_addendum16.md"
ADDENDUM_SHA = "509eb8a470fd517d0687229ea6c9200597cadb155ce847a67c2e848528ca492c"
TABS = HERE / "tables"
CUT_FROM = int(dt.datetime(2017, 1, 1, tzinfo=dt.timezone.utc).timestamp())
CUT_TO = int(dt.datetime(2022, 12, 1, tzinfo=dt.timezone.utc).timestamp())      # nothing from here on is kept
DISC_END = dl.DISCOVERY_END                                                      # 2019-01-01
MON_FIRST, MON_LAST = dt.date(2019, 1, 7), dt.date(2022, 11, 21)


def write_table(df, name, footer):
    p = TABS / name
    p.write_text("# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.6g"), encoding="utf-8", newline="\n")
    return str(p)


def main():
    t0 = time.time()
    assert hashlib.sha256(ADDENDUM.read_bytes()).hexdigest() == ADDENDUM_SHA, "addendum 16 changed"
    runs_root = runlog.default_runs_root()
    assert not (runs_root / RUN_ID).exists(), "%s exists already" % RUN_ID
    dh = dl.data_hash(C.REPO, C.EXPORT)
    df = dl.load_bars(C.REPO, C.EXPORT, "H1", "EURUSD", period="structure")
    t = df["time"].to_numpy(np.int64)
    t = t[(t >= CUT_FROM) & (t < CUT_TO)]
    del df
    w = TB.classify_weeks(t)
    mon = pd.to_datetime(w["monday"]).dt.date
    w["first_bar"] = [TB.name_edge(a, b) for a, b in zip(w["first_wd"], w["first_hour"])]
    w["last_bar"] = [TB.name_edge(a, b) for a, b in zip(w["last_wd"], w["last_hour"])]
    w["year"] = [m.year for m in mon]
    full = w[[MON_FIRST <= m <= MON_LAST for m in mon]].copy()
    disc = w[[dt.date(2017, 1, 2) <= m <= dt.date(2018, 12, 24) for m in mon]].copy()
    partial = w[[m == dt.date(2018, 12, 31) or m == dt.date(2022, 11, 28) for m in mon]].copy()
    assert len(full) > 200 and int(full["bars"].min()) > 0
    rng = "%s .. %s (bar times only)" % (dl.epoch_text(int(t.min()), True), dl.epoch_text(int(t.max()), True))
    run = runlog.Run({"run_id": RUN_ID, "started_utc": runlog.now_utc(), "script": SCRIPT, "arguments": [], "data_hash": dh, "export_name": C.EXPORT, "cost_model": dl.COST_MODEL,
                      "git_commit": runlog._git_commit(), "status": "running", "outputs": []})
    (runs_root / RUN_ID).mkdir(parents=True)
    run["dir"] = str(runs_root / RUN_ID)
    run.update(study="P1-TB02-confirmation-clock-bar-times", source="real", counted=False, period_read="structure (time column only)", addendum16_sha256=ADDENDUM_SHA,
               measurement_only="bar times; no price, no volume")
    runlog._write(run)
    ft = runlog.figure_footer(RUN_ID, dh, "EURUSD H1 %s" % rng) + " | loader period structure | addendum16 %s" % ADDENDUM_SHA[:16]
    cols = ["monday", "year", "kind", "mismatch", "first_bar", "last_bar", "bars", "pattern", "clock"]
    outs = []
    for name, d in (("confirmation_weeks", full), ("discovery_2017_2018_weeks", disc)):
        outs.append(write_table(d[cols], "tb_%s_%s.csv" % (RUN_ID, name), ft))
    outs.append(write_table(partial[cols].assign(clock="unclassified"), "tb_%s_partial_weeks.csv" % RUN_ID, ft))
    summ, other, chg, mm = [], [], [], []
    for lab, d in (("confirmation", full), ("discovery_2017_2018", disc)):
        for y, g in d.groupby("year"):
            row = {"set": lab, "year": y, "weeks": len(g)}
            for p in ("NY+7", "NY+8", "other"):
                row["pattern_" + p] = int((g["pattern"] == p).sum())
            for c_ in ("NY+7", "NY+8"):
                row["clock_" + c_] = int((g["clock"] == c_).sum())
            summ.append(row)
        n_o = int((d["pattern"] == "other").sum())
        summ.append({"set": lab, "year": "all", "weeks": len(d), "pattern_NY+7": int((d["pattern"] == "NY+7").sum()), "pattern_NY+8": int((d["pattern"] == "NY+8").sum()), "pattern_other": n_o,
                     "clock_NY+7": int((d["clock"] == "NY+7").sum()), "clock_NY+8": int((d["clock"] == "NY+8").sum()), "share_other": n_o / len(d)})
        o = d[d["pattern"] == "other"]
        other.append(o[cols].assign(set=lab))
        cl = d[d["pattern"] != "other"].reset_index(drop=True)
        prev = None
        for _, r in cl.iterrows():
            if prev is not None and r["pattern"] != prev["pattern"]:
                chg.append({"set": lab, "last_week_old_class": prev["monday"], "old_class": prev["pattern"], "first_week_new_class": r["monday"], "new_class": r["pattern"]})
            prev = r
        mm.append(d[d["mismatch"]][cols].assign(set=lab))
    outs.append(write_table(pd.DataFrame(summ), "tb_%s_class_counts_by_year.csv" % RUN_ID, ft))
    outs.append(write_table(pd.concat(other), "tb_%s_other_weeks.csv" % RUN_ID, ft))
    outs.append(write_table(pd.DataFrame(chg), "tb_%s_class_changes.csv" % RUN_ID, ft))
    outs.append(write_table(pd.concat(mm), "tb_%s_mismatch_weeks.csv" % RUN_ID, ft))
    runlog.finish_run(run, outs, "ok", notes={"bar_time_range": rng, "confirmation_weeks": len(full), "share_other_confirmation": float((full["pattern"] == "other").mean()),
                                              "wall_seconds": round(time.time() - t0, 1)})
    print("done", RUN_ID, len(full), "weeks; other share %.3f" % float((full["pattern"] == "other").mean()))


if __name__ == "__main__":
    main()
