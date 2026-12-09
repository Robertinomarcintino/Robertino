# -*- coding: utf-8 -*-
"""FOCUS-1 helpers (frozen text `library/exact/FOCUS1.md`, D-177).

fin_from_trades: the financing estimate in R of each stored trade, by the runner's own function
(research.p3_exact.run_level._financing, today's swap table), with the trade's bar indices rebuilt from its stored times.
The per-trade file of a run does not carry the financing (it is used only in the run's statistics), so FOCUS-1 rebuilds it;
checked against fresh discovery re-runs in research/tests/test_focus1_lib.py. Signal-close fills only (FOCUS-1 has no other)."""
import numpy as np

from research.p3_exact import kernel as K
from research.p3_exact import run_level as RL
from research.p3_exact import units as U

CODE_OF = {v: k for k, v in K.REASONS.items()}
CLOSE_EXITS = (K.R_XCC, K.R_OWNC, K.R_TIME, K.R_STRUCT)


def rebuild_tr(chart, t_signal, t_exit, side, fill, dist, reason_names, tf):
    """The kernel arrays the financing function needs, from stored trade columns. Raises if a time is not a bar time."""
    t = np.asarray(chart.t, np.int64)
    step = U.TF_SECONDS[tf]
    ts = np.asarray(t_signal, np.int64)
    ie = np.searchsorted(t, ts)
    if ((ie >= len(t)) | (t[np.minimum(ie, len(t) - 1)] != ts)).any():
        raise ValueError("a signal time is not a bar time of %s %s" % (chart.symbol, tf))
    reason = np.array([CODE_OF[x] for x in reason_names], dtype=np.int64)
    close_exit = np.isin(reason, CLOSE_EXITS)
    tx = np.asarray(t_exit, np.int64) - np.where(close_exit, step, 0)
    ix = np.searchsorted(t, tx)
    if ((ix >= len(t)) | (t[np.minimum(ix, len(t) - 1)] != tx)).any():
        raise ValueError("an exit time is not a bar time of %s %s" % (chart.symbol, tf))
    nb = np.minimum(ie + 1, len(t) - 1)
    nbnac = (t[nb] != t[ie] + step).astype(np.float64)
    return {"r": np.zeros(len(ie)), "ie": ie, "ix": ix, "reason": reason, "side": np.asarray(side, np.int64),
            "fill": np.asarray(fill, np.float64), "dist": np.asarray(dist, np.float64), "next_bar_not_at_close": nbnac}


def fin_from_trades(chart, t_signal, t_exit, side, fill, dist, reason_names, tf):
    """Financing in R per trade (positive = paid; NaN where the swap is not calculated), as the runner computes it."""
    tr = rebuild_tr(chart, t_signal, t_exit, side, fill, dist, reason_names, tf)
    if len(tr["ie"]) == 0:
        return np.zeros(0)
    return RL._financing(chart, tr, tf)


def net_with_financing(r_after, fin):
    """As research.p3_exact.stats.net_r with include_financing: r - fin, a missing estimate counted as 0."""
    f = np.asarray(fin, np.float64)
    return np.asarray(r_after, np.float64) - np.where(np.isfinite(f), f, 0.0)
