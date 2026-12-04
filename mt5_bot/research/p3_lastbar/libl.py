# -*- coding: utf-8 -*-
"""Workers of s3ap (registration of section 'lb' in research/p3_sessions/libses through its registries)."""
from __future__ import annotations

import numpy as np

from research.p3_openclose import oc
from research.p3_sessions import libses as LS
from research.p3_lastbar import lb

SEC = "lb"
FLOOR, SKIP = 0.0, 1e18          # LB-8: stops are defined in D by the addendum; no kernel floor / skip (as s3an VS-9)


def rules_text(d) -> str:
    return ("S3ap | %s | %s | %s | sessions: clock rule of s3am | LAST = last M15 bar of the session; RV = its tick volume / median tick volume of the last bar of the previous 20 used sessions (all 20 needed) | "
            "direction: body >= 10%% of range | classes ANY, RV >= 1.5, 2, 3 | market entry in the direction of LAST at the open of the first (OPEN) or second (OPEN2) M15 bar of the next session, stop 0.5 D or 1 D "
            "from the entry open, exit at the open of the last bar of that session (-X1: one bar earlier, D-074), no target | no kernel floor or skip, cost model cm-mt5-0.1, D-035, one position per definition and instrument"
            % (d[0], d[1], d[2]))


LS.PREFIX[SEC] = "LST"
LS.DEFS_EXTRA[SEC] = lb.defs_lb
LS.RULES_EXTRA[SEC] = rules_text


def prep_series(row: dict):
    u, st = LS.prep_m15(row)
    vol = u.frame["tick_volume"].to_numpy(np.float64)
    assert len(vol) == len(u.t) and np.array_equal(u.frame["time"].to_numpy(np.int64), u.t)
    A = LS.T.atr14(u.h, u.l, u.c)
    D, ta = LS.daily_state(u.t, row)
    sess = oc.session_times(u.t)
    return u, A, D, vol, sess


def prep_lb(row: dict, defs=None) -> dict:
    u, A, D, vol, sess = prep_series(row)
    n_used = int(sess["used"].sum())
    tab_s = sess["table"].assign(symbol=row["symbol"])
    if not n_used or not tab_s["has_break"].any():
        raise ValueError("no daily break with usable sessions (years with a break: %d)" % int(tab_s["has_break"].sum()))
    tab = lb.session_table(u.t, u.o, u.h, u.l, u.c, vol, sess)
    defs = defs or lb.defs_lb()
    sigs = [lb.lb_signals(u.t, u.o, u.h, u.l, u.c, A, D, tab, d) for d in defs]
    days = int(tab_s["weekdays_with_bars"][tab_s["has_break"]].sum())
    ex = {"sessions_candidates": int(len(sess["s"])), "sessions_ok": int(sess["ok"].sum()), "sessions_used": n_used, "weekdays_with_bars_in_break_years": days,
          "share_days_used": n_used / days if days else np.nan, "years_with_break": int(tab_s["has_break"].sum()), "sessions_with_rv": int(np.isfinite(tab["rv"]).sum())}
    return {"u": u, "A": A, "sigs": sigs, "extras": ex, "fb": tab_s, "floor": FLOOR, "skip": SKIP}


LS.PREP[SEC] = prep_lb


def part1_worker(task: dict) -> dict:
    row = task["row"]
    try:
        u, A, D, vol, sess = prep_series(row)
        tab = lb.session_table(u.t, u.o, u.h, u.l, u.c, vol, sess)
        rows, rat = lb.part1_counts(u.t, u.o, u.h, u.l, u.c, D, tab, row["symbol"], int(task["boundary"]))
        return {"rows": rows, "rat": rat, "table": sess["table"].assign(symbol=row["symbol"]), "t": u.t}
    except Exception as e:                                           # noqa: BLE001
        return {"rows": [], "rat": [], "error": "%s: %s" % (type(e).__name__, e)}
