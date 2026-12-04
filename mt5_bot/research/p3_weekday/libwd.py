# -*- coding: utf-8 -*-
"""Workers of s3ao: registration of section 'wd' in libses; instrument prep, union proof worker, part-2 move worker."""
from __future__ import annotations

import numpy as np

from research.p3_openclose import oc
from research.p3_sessions import libses as LS
from research.p3_sessions import sessions as SS
from research.p3_setups.sim import core
from research.p3_weekday import wd

SEC = "wd"


def rules_text(d) -> str:
    setup, filt, ex_ = d
    if setup.startswith("SESS"):
        return ("S3ao part 2 | %s | %s | %s | buy or sell at the open of the second M15 bar of every used session whose first bar has the given weekday (server date), exit at the open of the last bar "
                "(-X1: one bar earlier, D-074), stop 0.5 D from the entry open, no target | sessions: clock rule of s3am | kernel floor 0.5 A and skip 4 A, cost model cm-mt5-0.1, D-035, one position per definition and "
                "instrument" % d)
    return ("S3ao part 1 | %s | %s | %s | the s3am definition (rule / k / stop) restricted to the used sessions whose first bar has the given weekday (server date, Monday to Friday); sessions, candles, entries, stops, "
            "exits exactly as s3am (-X1: exit one bar earlier, D-074) | %s" % (setup, filt, ex_, "kernel floor 0.5 A and skip 4 A, cost model cm-mt5-0.1, D-035, one position per definition and instrument"))


LS.PREFIX[SEC] = "WDY"
LS.DEFS_EXTRA[SEC] = wd.defs_wd
LS.RULES_EXTRA[SEC] = rules_text


def prep_series(row: dict):
    u, st = LS.prep_m15(row)
    A = LS.T.atr14(u.h, u.l, u.c)
    D, ta = LS.daily_state(u.t, row)
    sess = oc.session_times(u.t)
    return u, A, D, sess


def prep_wd(row: dict, defs=None) -> dict:
    u, A, D, sess = prep_series(row)
    n_used = int(sess["used"].sum())
    tab = sess["table"].assign(symbol=row["symbol"])
    if not n_used or not tab["has_break"].any():
        raise ValueError("no daily break with usable sessions (years with a break: %d)" % int(tab["has_break"].sum()))
    wk = wd.weekday_of_sessions(u.t, sess)
    defs = defs or wd.defs_wd()
    sigs = [wd.wd_signals(u.t, u.o, u.h, u.l, u.c, A, D, sess, wk, d) for d in defs]
    cnt = np.bincount(wk[sess["used"]], minlength=7)
    days = int(tab["weekdays_with_bars"][tab["has_break"]].sum())
    ex = {"sessions_candidates": int(len(sess["s"])), "sessions_ok": int(sess["ok"].sum()), "sessions_used": n_used, "weekdays_with_bars_in_break_years": days,
          "years_with_break": int(tab["has_break"].sum()), **{"used_" + n: int(cnt[i]) for i, n in enumerate(("mon", "tue", "wed", "thu", "fri", "sat", "sun"))}}
    return {"u": u, "A": A, "sigs": sigs, "extras": ex, "fb": tab, "floor": core.FLOOR_A, "skip": core.SKIP_A}


LS.PREP[SEC] = prep_wd

FIELDS = ("status", "i_ent", "i_exit", "fill", "exit_px", "dist")


def proof_worker(task: dict) -> dict:
    """Union proof on real data: for every base definition (the 27 of s3am with their -X1 versions' base, and the plain LONG / SHORT sessions) the five weekday versions together must reproduce the
    unrestricted definition restricted to sessions opening Monday-Friday: same signals (bar, side, stop, exit bar) and the same kernel outcomes (net spreads). Sessions opening Saturday / Sunday are counted."""
    core.warmup()
    row = task["row"]
    try:
        u, A, D, sess = prep_series(row)
    except Exception as e:                                           # noqa: BLE001
        return {"error": "%s: %s" % (type(e).__name__, e)}
    wk = wd.weekday_of_sessions(u.t, sess)
    S = sess["s"]
    used = sess["used"]
    out = []
    bases = [(d[0], d[1], d[2]) for d in oc.defs_am()] + [("SESS", s, "SD05") for s in wd.SIDES]
    for moved in (False, True):
        for b in bases:
            bd = (b[0] + ("-X1" if moved else "") + "@ALL", b[1], b[2])
            sb = wd.wd_signals(u.t, u.o, u.h, u.l, u.c, A, D, sess, wk, bd, all_days=True)
            parts = [wd.wd_signals(u.t, u.o, u.h, u.l, u.c, A, D, sess, wk, (b[0] + ("-X1" if moved else "") + "@" + w, b[1], b[2])) for w in wd.WD]
            cat = {k: np.concatenate([p[k] for p in parts]) for k in sb}
            o_ = np.argsort(cat["i"], kind="stable")
            cat = {k: v[o_] for k, v in cat.items()}
            qb = np.searchsorted(S, sb["i"] + 1, side="right") - 1          # session of the entry bar
            weekend = wk[qb] > 4 if len(qb) else np.zeros(0, bool)
            keep = ~weekend
            sbk = {k: v[keep] for k, v in sb.items()}
            same_sig = len(sbk["i"]) == len(cat["i"]) and all(np.array_equal(sbk[k], cat[k]) if k in ("i", "side", "xbar", "etype", "tmode", "xmode", "expire") else np.allclose(sbk[k], cat[k], equal_nan=True)
                                                              for k in sbk)
            diff_out = -1
            if same_sig and len(cat["i"]):
                r1 = SS.run_ses(u.o, u.h, u.l, u.c, u.sp, u.ok, sbk)
                r2 = SS.run_ses(u.o, u.h, u.l, u.c, u.sp, u.ok, cat)
                diff_out = int(sum(int((~np.isclose(r1[f], r2[f], equal_nan=True)).sum()) if f in ("fill", "exit_px", "dist") else int((r1[f] != r2[f]).sum()) for f in FIELDS))
                rb = SS.run_ses(u.o, u.h, u.l, u.c, u.sp, u.ok, sb)
                n_taken_base = int((rb["status"] == 0).sum())
                n_taken_union = int((r2["status"] == 0).sum())
                n_blocked_base = int((rb["status"] == core.ST_BLOCKED).sum())
            else:
                n_taken_base = n_taken_union = n_blocked_base = -1
            out.append({"symbol": row["symbol"], "moved": moved, "base": "%s|%s|%s" % b, "signals_base_all_days": int(len(sb["i"])), "signals_base_weekend_sessions": int(weekend.sum()),
                        "signals_base_mon_fri": int(keep.sum()), "signals_union": int(len(cat["i"])), "same_signals": bool(same_sig), "outcome_field_mismatches": diff_out,
                        "trades_base_all_days": n_taken_base, "trades_union": n_taken_union, "base_blocked_one_position": n_blocked_base})
    cnt = np.bincount(wk[used], minlength=7)
    return {"rows": out, "used_by_weekday": [int(x) for x in cnt], "symbol": row["symbol"]}


def move_worker(task: dict) -> dict:
    row = task["row"]
    try:
        u, A, D, sess = prep_series(row)
        wk = wd.weekday_of_sessions(u.t, sess)
        return {"rows": wd.session_moves(u.t, u.o, D, sess, wk, int(task["boundary"])), "t": u.t}
    except Exception as e:                                           # noqa: BLE001
        return {"rows": [], "error": "%s: %s" % (type(e).__name__, e)}
