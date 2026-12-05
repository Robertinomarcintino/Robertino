# -*- coding: utf-8 -*-
"""s3aw (addendum 14): the euro in European and in US business hours. Pure functions, no data access.

Time convention (addendum 14): London time -> server time through the time-zone database: London wall time -> New York wall time -> + 7 hours (server = New York + 7 hours).
The loader labels a bar by its OPEN time on the server clock (epoch of the naive server date-time read as UTC); a trade enters / exits at the open of the H1 bar that starts at the hour.
Definitions: W1 = sell 05:00, buy back 13:00 London; W2 = buy 13:00, sell 21:00 London; W3 = W1 and W2 (their trades pooled, each leg skipped on its own).
Costs (cm-mt5-0.1, H1 forex as in the other sections): bars are bid prices; a long pays the ask (open + spread of the entry bar) at entry and sells at the bid open at exit; a short sells at the bid open and buys
back at the ask (open + spread of the EXIT bar); round-trip commission in price units; entry bar must pass the D-035 spread test; no financing (flat before the daily break)."""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

LONDON = ZoneInfo("Europe/London")
NEWYORK = ZoneInfo("America/New_York")
SERVER_MINUS_NY = dt.timedelta(hours=7)
DEFS = {"W1": [(-1, 5, 13)], "W2": [(+1, 13, 21)], "W3": [(-1, 5, 13), (+1, 13, 21)]}     # (side, entry London hour, exit London hour)
BP = 1e4


def london_to_server_epoch(day: dt.date, hour: int) -> int:
    """Server-clock epoch (naive server date-time read as UTC) of London wall time ``day`` ``hour``:00."""
    lon = dt.datetime(day.year, day.month, day.day, hour, 0, tzinfo=LONDON)
    ny = lon.astimezone(NEWYORK).replace(tzinfo=None)
    srv = ny + SERVER_MINUS_NY
    return int(srv.replace(tzinfo=dt.timezone.utc).timestamp())


def server_epoch_to_london(t: int) -> dt.datetime:
    """London wall time (aware) of the bar that opens at server epoch ``t``."""
    srv = dt.datetime.fromtimestamp(int(t), dt.timezone.utc).replace(tzinfo=None)
    ny = (srv - SERVER_MINUS_NY).replace(tzinfo=NEWYORK)
    return ny.astimezone(LONDON)


def london_hours_of(t: np.ndarray) -> tuple:
    """(London hour 0..23, London calendar date as datetime64[D]) of each bar open time."""
    h = np.empty(len(t), np.int8)
    d = np.empty(len(t), "datetime64[D]")
    cache = {}
    for k, x in enumerate(np.asarray(t, np.int64)):
        x = int(x)
        r = cache.get(x)
        if r is None:
            ld = server_epoch_to_london(x)
            r = cache[x] = (ld.hour, np.datetime64(ld.date()))
        h[k], d[k] = r
    return h, d


def dst_mismatch(day: dt.date) -> bool:
    """True when London and New York are not 5 hours apart on ``day`` (mid-March and late October / early November weeks)."""
    n = dt.datetime(day.year, day.month, day.day, 12, 0)
    off_l = n.replace(tzinfo=LONDON).utcoffset()
    off_n = n.replace(tzinfo=NEWYORK).utcoffset()
    return (off_l - off_n) != dt.timedelta(hours=5)


def weekdays(first: dt.date, last: dt.date) -> list:
    out = []
    d = first
    while d <= last:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def build_trades(t, o, sp, ok, comm, days, defn: str, costs: bool = True) -> tuple:
    """Trades of one definition on one instrument. Returns (DataFrame of trades, DataFrame of skipped legs).
    t, o: bar open times (server epoch) and bid opens; sp: spread in price per bar; ok: D-035 entry test per bar; comm: round-trip commission in price units.
    With costs=False the D-035 entry test is not applied and the cost columns are zero (description only)."""
    t = np.asarray(t, np.int64)
    rows, skips = [], []
    for day in days:
        mm = dst_mismatch(day)
        for leg, (side, he, hx) in enumerate(DEFS[defn]):
            te, tx = london_to_server_epoch(day, he), london_to_server_epoch(day, hx)
            ie, ix = int(np.searchsorted(t, te)), int(np.searchsorted(t, tx))
            has_e = ie < len(t) and t[ie] == te
            has_x = ix < len(t) and t[ix] == tx
            leg_name = "W1" if (side < 0) else "W2"
            if not (has_e and has_x):
                skips.append({"day": day, "leg": leg_name, "reason": "no entry bar" if not has_e and has_x else ("no exit bar" if has_e else "no entry and no exit bar")})
                continue
            if costs and not bool(ok[ie]):
                skips.append({"day": day, "leg": leg_name, "reason": "entry hour fails D-035 spread test"})
                continue
            gross_px = side * (o[ix] - o[ie])
            spread_px = (sp[ie] if side > 0 else sp[ix]) if costs else 0.0
            comm_px = comm if costs else 0.0
            px0 = o[ie]
            rows.append({"day": day, "leg": leg_name, "side": side, "t_entry": te, "t_exit": tx, "i_entry": ie, "i_exit": ix, "dst_mismatch": mm,
                         "entry_server_hour": (te // 3600) % 24, "exit_server_hour": (tx // 3600) % 24, "exit_next_day": (tx // 86400) != (te // 86400),
                         "gross_bp": gross_px / px0 * BP, "spread_bp": spread_px / px0 * BP, "comm_bp": comm_px / px0 * BP,
                         "net_bp": (gross_px - spread_px - comm_px) / px0 * BP})
    tr = pd.DataFrame(rows, columns=["day", "leg", "side", "t_entry", "t_exit", "i_entry", "i_exit", "dst_mismatch", "entry_server_hour", "exit_server_hour", "exit_next_day",
                                     "gross_bp", "spread_bp", "comm_bp", "net_bp"])
    sk = pd.DataFrame(skips, columns=["day", "leg", "reason"])
    return tr, sk
