# -*- coding: utf-8 -*-
"""Workers of s3am. Reuses research/p3_sessions: kernel (sessions._core_ses / run_ses), signal containers, the generic instrument / cell-statistics / benchmark workers of libses (two passes, trade files,
survivor statistics, random benchmark). New here: session detection by the clock rule, candles, the five rules (oc.py), part-1 counts."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_openclose import oc
from research.p3_sessions import libses as LS
from research.p3_setups.sim import core

SEC = "am"


def rules_text(d) -> str:
    return ("S3am | %s | %s | %s | sessions: per instrument and calendar year the server time of day at which a break of >= 45 min most often ends (E) and the time of the last bar before it (C); session used when "
            "first bar, last bar and >= 80%% of the bars between exist and the same for the previous session | candle = k M15 bars as one, UP/DOWN when the body is >= 10%% of the range | entry at the open of bar k+1 "
            "(CL-F: bar 2), no target, exit at the open of the last M15 bar (-X1: one bar earlier) | stop SO far end of the opening candle +/- 0.1 A, SD 0.5 D from the entry open | cost model cm-mt5-0.1, kernel floor "
            "0.5 A and skip 4 A, D-035, one position per definition and instrument" % (d[0], d[1], d[2]))


LS.DEFS_EXTRA[SEC] = oc.defs_am
LS.RULES_EXTRA[SEC] = rules_text


def prep_am(row: dict, defs=None) -> dict:
    u, st = LS.prep_m15(row)
    A = LS.T.atr14(u.h, u.l, u.c)
    D, ta = LS.daily_state(u.t, row)
    sess = oc.session_times(u.t)
    n_used = int(sess["used"].sum())
    tab = sess["table"].assign(symbol=row["symbol"])
    if not n_used or not tab["has_break"].any():
        raise ValueError("no daily break with usable sessions (years with a break: %d)" % int(tab["has_break"].sum()))
    defs = defs or oc.defs_am()
    sigs = [oc.am_signals(u.t, u.o, u.h, u.l, u.c, A, D, sess, d) for d in defs]
    days = int(tab["weekdays_with_bars"][tab["has_break"]].sum())
    ex = {"sessions_candidates": int(len(sess["s"])), "sessions_ok": int(sess["ok"].sum()), "sessions_used": n_used, "weekdays_with_bars_in_break_years": days,
          "share_days_used": n_used / days if days else np.nan, "years_with_break": int(tab["has_break"].sum())}
    return {"u": u, "A": A, "sigs": sigs, "extras": ex, "fb": tab, "floor": core.FLOOR_A, "skip": core.SKIP_A}


LS.PREP[SEC] = prep_am


def part1_worker(task: dict) -> dict:
    row = task["row"]
    try:
        u, st = LS.prep_m15(row)
        D, ta = LS.daily_state(u.t, row)
        sess = oc.session_times(u.t)
        rows = oc.part1_counts(u.t, u.o, u.h, u.l, u.c, D, sess, row["symbol"], int(task["boundary"]))
        return {"rows": rows, "table": sess["table"].assign(symbol=row["symbol"]), "t": u.t}
    except Exception as e:                                           # noqa: BLE001
        return {"rows": [], "error": "%s: %s" % (type(e).__name__, e)}
