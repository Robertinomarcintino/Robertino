# -*- coding: utf-8 -*-
"""Overnight financing rates for the simulator (open issue I-027: historical swap/financing instead of today's table).

Units: percent per annum, as the source gives. A rate is the one in force on the calendar date asked (retrospective
cost parameter, not a trading signal): the latest non-missing observation dated on or before the date, carried forward
in time only, no `available_from` lag, no discovery restriction. Dates on/after the sealed cut are refused.
If the carried value is older than the staleness cap, NaN is returned (never an older guess).

Precedence (first series with a fresh value wins), per currency:
  USD  SOFR (from its first observation, 2018-04-03)  >  EFFR (from 2000-07-03)  >  DFF
  EUR  ECBESTRVOLWGTTRMDMNRT (euro short-term rate, from 2019-10-01)  >  IRSTCI01EZM156N (OECD euro-area call money rate,
       monthly average, a market rate: the closest thing to EONIA on the two hosts)  >  ECBDFR (ECB deposit facility rate,
       a policy floor rate, last resort)
  GBP  IUDSOIA (SONIA)
  JPY  IRSTCI01JPM156N (OECD call money rate, monthly)
  AUD  IRSTCI01AUM156N (OECD call money rate, monthly)
  CHF  IRSTCI01CHM156N (OECD call money rate, monthly)
Staleness cap: daily series 10 calendar days, monthly series 62 days.
Day-count the caller should assume (market convention, NOT in the data): USD, EUR, JPY, CHF accrue ACT/360; GBP and AUD
ACT/365. Daily accrual = rate/100 * calendar_days_held / basis (a Friday night held over the weekend is 3 calendar days).
The broker's own markup over the benchmark is not in these series.
"""
import datetime as dt
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import rules
from .store import cache_dir

PRECEDENCE = {
    "USD": ["SOFR", "EFFR", "DFF"],
    "EUR": ["ECBESTRVOLWGTTRMDMNRT", "IRSTCI01EZM156N", "ECBDFR"],
    "GBP": ["IUDSOIA"],
    "JPY": ["IRSTCI01JPM156N"],
    "AUD": ["IRSTCI01AUM156N"],
    "CHF": ["IRSTCI01CHM156N"],
}
_STALE = {"daily": 10, "monthly": 62}


@lru_cache(maxsize=64)
def _read(path, mtime):
    L = Path(path).read_text(encoding="utf-8").splitlines()
    head = L[0].split("\t")
    i_d, i_v = head.index("date"), head.index("value")
    d, v = [], []
    for ln in L[1:]:
        p = ln.split("\t")
        if ln and p[i_v] != "":
            d.append(dt.date.fromisoformat(p[0]))
            v.append(float(p[i_v]))
    return np.array(d, dtype="datetime64[D]"), np.array(v)


def _series(name, cache):
    p = cache_dir(cache) / "fred" / (name + ".tsv")
    if not p.is_file():
        return None
    return _read(str(p), p.stat().st_mtime_ns)


def overnight_rates(ccy, dates, cache=None):
    """Vector of rates (percent p.a.) for `dates` (sequence of datetime.date / datetime64[D]); NaN where no fresh value."""
    ccy = ccy.upper()
    if ccy not in PRECEDENCE:
        raise KeyError("no overnight rate configured for %s (have %s)" % (ccy, sorted(PRECEDENCE)))
    q = np.asarray(dates, dtype="datetime64[D]")
    if q.size and q.max() >= np.datetime64(rules.SEALED_DATE):
        raise ValueError("dates on/after the sealed cut %s are refused" % rules.SEALED_DATE)
    out = np.full(q.shape, np.nan)
    for name in PRECEDENCE[ccy]:
        s = _series(name, cache)
        if s is None:
            continue
        d, v = s
        pos = np.searchsorted(d, q, side="right") - 1
        ok = pos >= 0
        age = np.full(q.shape, 10 ** 6, np.int64)
        age[ok] = (q[ok] - d[pos[ok]]).astype(np.int64)
        cap = _STALE[rules.FRED_SERIES[name][1].split()[0]]
        fresh = ok & (age <= cap) & np.isnan(out)
        out[fresh] = v[pos[fresh]]
    return out


def overnight_rate(ccy, date, cache=None):
    return float(overnight_rates(ccy, [date], cache)[0])


def usd_overnight_rate(date, cache=None):
    """USD overnight rate in percent p.a. for a calendar date (datetime.date); SOFR, else EFFR, else DFF."""
    return overnight_rate("USD", date, cache)
