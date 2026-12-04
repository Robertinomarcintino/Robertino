# -*- coding: utf-8 -*-
"""Workers of s3an. Reuses research/p3_sessions (kernel, signal containers, instrument worker with two passes, cell statistics, benchmark) and the sessions of research/p3_openclose.
New here: relative volume, spikes, direction rules, signals (vs.py), part-1 counts."""
from __future__ import annotations

import numpy as np

from research.p3_openclose import oc
from research.p3_sessions import libses as LS
from research.p3_volspike import vs

SEC = "vs"
FLOOR, SKIP = 0.0, 1e18          # VS-9: the stops are defined in D by the addendum; the kernel's 0.5 A floor and 4 A skip do not apply (as s3ag)


def rules_text(d) -> str:
    return ("S3an | %s | %s | %s | sessions: clock rule of s3am | RV = tick volume / median tick volume of the bars at the same clock time in the previous 20 used sessions (all 20 needed) | window LATE = the seven "
            "bars before the last bar, BODY = fifth bar to the bar before the last | spike = highest RV in the window >= threshold (2, 3, 5); control = highest RV < 1.5 | direction BAR: spike bar body >= 10%% of range; "
            "AFTER: move from the spike bar open to the open of the last bar (OVN: to the OVN entry bar open, window to the bar before it) >= 0.1 A | OVN: market entry at the open of the last bar but one, stop 1 D, exit at the "
            "open of the last bar of the next session; NXT: entry at the open of the second bar of the next session, stop 0.5 D, exit at the open of its last bar | -X1: exit one bar earlier (D-074) | no target, "
            "no kernel floor or skip (VS-9), cost model cm-mt5-0.1, D-035, one position per definition and instrument" % (d[0], d[1], d[2]))


LS.PREFIX[SEC] = "VSP"
LS.DEFS_EXTRA[SEC] = vs.defs_vs
LS.RULES_EXTRA[SEC] = rules_text


def prep_series(row: dict):
    u, st = LS.prep_m15(row)
    vol = u.frame["tick_volume"].to_numpy(np.float64)
    assert len(vol) == len(u.t) and np.array_equal(u.frame["time"].to_numpy(np.int64), u.t)
    A = LS.T.atr14(u.h, u.l, u.c)
    D, ta = LS.daily_state(u.t, row)
    sess = oc.session_times(u.t)
    return u, A, D, vol, sess


def prep_vs(row: dict, defs=None) -> dict:
    u, A, D, vol, sess = prep_series(row)
    n_used = int(sess["used"].sum())
    tab_s = sess["table"].assign(symbol=row["symbol"])
    if not n_used or not tab_s["has_break"].any():
        raise ValueError("no daily break with usable sessions (years with a break: %d)" % int(tab_s["has_break"].sum()))
    tab = vs.session_table(u.t, u.o, u.h, u.l, u.c, A, D, vol, sess)
    defs = defs or vs.defs_vs()
    sigs = [vs.vs_signals(u.t, u.o, u.h, u.l, u.c, A, D, tab, d) for d in defs]
    days = int(tab_s["weekdays_with_bars"][tab_s["has_break"]].sum())
    ex = {"sessions_candidates": int(len(sess["s"])), "sessions_ok": int(sess["ok"].sum()), "sessions_used": n_used, "weekdays_with_bars_in_break_years": days,
          "share_days_used": n_used / days if days else np.nan, "years_with_break": int(tab_s["has_break"].sum()), "sessions_with_rv_late_full": int(np.isfinite(tab["rv"][:, 0, 0]).sum()),
          "sessions_with_rv_body_full": int(np.isfinite(tab["rv"][:, 1, 0]).sum())}
    return {"u": u, "A": A, "sigs": sigs, "extras": ex, "fb": tab_s, "floor": FLOOR, "skip": SKIP}


LS.PREP[SEC] = prep_vs


def part1_worker(task: dict) -> dict:
    row = task["row"]
    try:
        u, A, D, vol, sess = prep_series(row)
        tab = vs.session_table(u.t, u.o, u.h, u.l, u.c, A, D, vol, sess)
        rows, hist = vs.part1_counts(u.t, u.o, u.h, u.l, u.c, D, tab, row["symbol"], int(task["boundary"]))
        return {"rows": rows, "hist": hist, "table": sess["table"].assign(symbol=row["symbol"]), "t": u.t}
    except Exception as e:                                           # noqa: BLE001
        return {"rows": [], "hist": [], "error": "%s: %s" % (type(e).__name__, e)}
