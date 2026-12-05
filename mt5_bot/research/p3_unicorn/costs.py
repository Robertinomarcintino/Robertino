# -*- coding: utf-8 -*-
"""s3ax: results of a trade list in units of the initial risk and in percent, before and after cm-mt5-0.1.
Bars are bid prices. The levels (stop, target) and the sequence of trades are those of the indicator on the bid bars; the costs are then charged on each trade:
a long buys at the ask (close of the entry bar + spread of the entry bar) and sells at the bid; a short sells at the bid and buys back at the ask (exit price + spread of the exit bar);
round-trip commission in price units; financing (price units, positive = paid) for the server midnights held, as the M1 sections charge it.
1 R = the indicator's initial risk |entry close - stop|."""
from __future__ import annotations

import numpy as np


def price_trades(side, ie, ix, entry, exitp, stop, sp, comm, fin):
    side = np.asarray(side, np.float64)
    entry = np.asarray(entry, np.float64)
    exitp = np.asarray(exitp, np.float64)
    risk = np.abs(entry - np.asarray(stop, np.float64))
    gross_px = side * (exitp - entry)
    spread_px = np.where(side > 0, sp[ie], sp[ix])
    cost_px = spread_px + comm
    net_nofin_px = gross_px - cost_px
    net_px = net_nofin_px - np.asarray(fin, np.float64)
    return {"risk": risk, "gross_px": gross_px, "spread_px": spread_px, "cost_px": cost_px, "fin_px": np.asarray(fin, np.float64),
            "gross_r": gross_px / risk, "net_nofin_r": net_nofin_px / risk, "net_r": net_px / risk, "cost_r": cost_px / risk, "fin_r": np.asarray(fin, np.float64) / risk,
            "gross_pct": gross_px / entry * 100.0, "net_nofin_pct": net_nofin_px / entry * 100.0, "net_pct": net_px / entry * 100.0}
