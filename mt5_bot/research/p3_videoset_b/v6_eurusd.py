# -*- coding: utf-8 -*-
"""V6 of addendum 17 (s3az, row A10): EUR/USD short in the London morning, the video's own rule. EURUSD H1. Pure functions, no data access.

Written reading (addendum 17, V6): sell at the open of the bar that starts at 9:00 London, buy back at the open of the bar that starts at 13:00 London, Monday to Friday; stop 1% above the fill,
checked on the bars' highs plus the spread; London time turned into bar time with the measured clock of addendum 16 (``homehours.london_to_server_epoch_c``; the three undecidable weeks are skipped).
Common parts (§3c, addendum 17): bars are bid prices; a short fills at the bid open; the stop is a buy order on the ask: it is hit in a bar when high + spread of that bar reaches the stop price; it is checked from the entry bar
to the bar before the exit bar (the exit bar's own open is the planned exit); if the ASK open of the bar (open + spread) is at or beyond the stop price the exit is at that open, otherwise at the stop price (a stop price is an ask price: no
further spread is added to it). A planned exit buys back at the ask: open of the exit bar + spread of the exit bar. Commission: round trip, price units, as ``homehours``. The entry bar must pass the D-035 spread test (as W1c).
Before costs (gross) = fill - (exit ask - spread of the exit bar), i.e. the move of the bid; after costs (net) = fill - exit ask - commission. For a trade that is not stopped this is exactly ``homehours.build_trades``.
Reported in basis points of the entry price, as §3aw / §3ay."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from research.p3_homehours import homehours as HH

BP = HH.BP
ENTRY_LONDON_HOUR = 9
EXIT_LONDON_HOUR = 13
STOP_FRAC = 0.01
COLS = ["day", "side", "t_entry", "t_exit", "i_entry", "i_exit", "exit_kind", "stopped", "entry_server_hour", "exit_server_hour",
        "gross_bp", "spread_bp", "comm_bp", "net_bp"]


def trading_days(first: dt.date, last: dt.date) -> list:
    """Monday to Friday between the two dates (London calendar dates, both included)."""
    return HH.weekdays(first, last)


def build_trades_v6(t, o, h, sp, ok, comm, days, stop_frac: float = STOP_FRAC, mapper=None) -> tuple:
    """Trades of V6 on one instrument. Returns (DataFrame of trades, DataFrame of skipped days).
    t: bar open times (server epoch); o, h: bid open and high; sp: spread in price units per bar; ok: D-035 entry test per bar; comm: round-trip commission in price units."""
    t = np.asarray(t, np.int64)
    mp = mapper or HH.london_to_server_epoch_c
    rows, skips = [], []
    for day in days:
        te, tx = mp(day, ENTRY_LONDON_HOUR), mp(day, EXIT_LONDON_HOUR)
        if te is None or tx is None:
            skips.append({"day": day, "reason": "clock of the week not decidable (addendum 16)"})
            continue
        ie, ix = int(np.searchsorted(t, te)), int(np.searchsorted(t, tx))
        has_e = ie < len(t) and t[ie] == te
        has_x = ix < len(t) and t[ix] == tx
        if not (has_e and has_x):
            skips.append({"day": day, "reason": "no entry bar" if not has_e and has_x else ("no exit bar" if has_e else "no entry and no exit bar")})
            continue
        if not bool(ok[ie]):
            skips.append({"day": day, "reason": "entry hour fails D-035 spread test"})
            continue
        fill = float(o[ie])
        stop = fill * (1.0 + stop_frac)
        kind, j_exit, exit_ask, spread_px = "time", ix, float(o[ix] + sp[ix]), float(sp[ix])
        for j in range(ie, ix):
            if h[j] + sp[j] >= stop:
                if j > ie and o[j] + sp[j] >= stop:
                    kind, exit_ask = "gap", float(o[j] + sp[j])
                else:
                    kind, exit_ask = "stop", float(stop)
                j_exit, spread_px = j, float(sp[j])
                break
        gross_px = fill - (exit_ask - spread_px)
        net_px = fill - exit_ask - comm
        rows.append({"day": day, "side": -1, "t_entry": te, "t_exit": int(t[j_exit]) if kind != "time" else tx, "i_entry": ie, "i_exit": j_exit, "exit_kind": kind, "stopped": kind != "time",
                     "entry_server_hour": (te // 3600) % 24, "exit_server_hour": (int(t[j_exit]) // 3600) % 24,
                     "gross_bp": gross_px / fill * BP, "spread_bp": spread_px / fill * BP, "comm_bp": comm / fill * BP, "net_bp": net_px / fill * BP})
    return pd.DataFrame(rows, columns=COLS), pd.DataFrame(skips, columns=["day", "reason"])
