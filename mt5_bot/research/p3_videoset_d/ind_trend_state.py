# -*- coding: utf-8 -*-
"""The lead's own trend-state rule (not a port of any script).

state = +1 where the close is above a reference, -1 where it is at or below it (a tie counts as -1), 0 where the reference does not exist yet.
Reference, mode "momentum": the close `length` bars back, c[i - length]. Mode "sma": the simple average of the last `length` closes including bar i.
Causal: the value at bar i uses bars <= i only.
"""
from __future__ import annotations

import numpy as np

USES_VOLUME = False

META = {
    "name": "Trend state (close vs. momentum reference or SMA)",
    "author": "lead (own rule, not a port)",
    "source_file": None,
    "source_sha256": None,
    "pine_version": None,
    "defaults": {"mode": "momentum", "length": 120},
    "outputs": {
        "state": {"kind": "side", "desc": "+1 close above the reference, -1 close at or below it (tie = -1), 0 where the reference is NaN. Direction role."},
        "ref": {"kind": "line", "desc": "the reference: close `length` bars back (momentum) or the SMA of the last `length` closes (sma); NaN during warm-up."},
        "turn_up": {"kind": "event", "desc": "state is +1 and the previous bar's state is -1. Signal role, long."},
        "turn_down": {"kind": "event", "desc": "state is -1 and the previous bar's state is +1. Signal role, short."},
    },
}

MODES = ("momentum", "sma")


def compute(bars, mode="momentum", length=120):
    if mode not in MODES:
        raise ValueError("mode must be one of %s, got %r" % (MODES, mode))
    if isinstance(length, bool) or int(length) != length or int(length) < 1:
        raise ValueError("length must be an integer >= 1, got %r" % (length,))
    length = int(length)
    c = np.asarray(bars["c"], dtype=np.float64)
    n = len(c)
    ref = np.full(n, np.nan)
    if mode == "momentum":
        if n > length:
            ref[length:] = c[:n - length]
    elif n >= length:
        cs = np.concatenate(([0.0], np.cumsum(c)))
        ref[length - 1:] = (cs[length:] - cs[:n - length + 1]) / length
    ok = ~np.isnan(ref)
    state = np.zeros(n)
    with np.errstate(invalid="ignore"):
        state[ok] = np.where(c[ok] > ref[ok], 1.0, -1.0)
    prev = np.zeros(n)
    prev[1:] = state[:-1]
    return {"state": state, "ref": ref, "turn_up": (state == 1) & (prev == -1), "turn_down": (state == -1) & (prev == 1)}
